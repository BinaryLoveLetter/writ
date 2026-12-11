"""
章节生成引擎 - 专业版

核心功能：
1. 智能章节生成（基于大纲和上下文）
2. 质量检查（AI感检测、连贯性、一致性）
3. 自动重试机制
4. Token使用统计
"""

import asyncio
import json
import logging
from typing import Optional, Dict, List
from datetime import datetime

from web.api.services.novel_generator import (
    GenerationConfig,
    ChapterQuality,
    QualityIssue,
    RateLimiter,
    estimate_cost,
)
from web.database import get_connection, fetch_one, fetch_all, execute_query, async_fetch_one, async_fetch_all, async_execute_query
from web.api.services.reference_search import search_references_for_generation, format_reference_styles
from web.api.services.reference_policy import normalize_reference_ids, resolve_reference_mode
from llm_client import LLMClient
from web.api.services.quality_prompts import (
    PromptAssembler,
    detect_chapter_rhythm,
)
from web.api.services.chapter_character_format import format_character_info
from web.api.services.chapter_context_hygiene import ContextHygienePipeline
from web.api.services.chapter_memory_extractors import extract_character_states, extract_foreshadowing, extract_dynamic_character_states
from web.api.services.chapter_plot_repetition import check_plot_repetition
from web.api.services.chapter_quality_thresholds import resolve_quality_thresholds
from web.api.services.chapter_quality_metrics import calc_coherence, calc_consistency
from web.api.services.chapter_rule_audit import rule_based_audit
from web.api.services.chapter_task_registry import ChapterTaskRegistry
from web.api.services.chapter_text_tools import (
    _check_timeline_consistency,
    _extract_evidence,
    apply_patches,
    generate_search_replace_patches,
)

from web.api.services.chapter_lifecycle_tracker import ChapterLifecycleTracker
from web.api.services.artifact_store import create_artifact

logger = logging.getLogger(__name__)

# 自然度规则分采用百分制，越高越自然；低分提示与自动润色使用同一阈值。
NATURALNESS_POLISH_THRESHOLD = 60.0


def _artifact_source_refs(context: Dict) -> Dict:
    novel = context.get("novel") or {}
    outline = context.get("outline") or {}
    return {
        "reference_mode": novel.get("reference_mode"),
        "reference_ids": novel.get("reference_ids"),
        "outline_id": outline.get("id"),
        "chapter_number": outline.get("chapter_number"),
        "has_memory_context": bool(context.get("memory_context")),
    }


def _artifact_plan_content(context: Dict, chapter_number: int) -> str:
    outline = context.get("outline") or {}
    return json.dumps(
        {
            "chapter_number": chapter_number,
            "title": outline.get("title") or "",
            "outline": outline.get("outline") or "",
            "source": "chapter_engine.prepare_context",
        },
        ensure_ascii=False,
        sort_keys=True,
    )


class PublishGateBlockedError(RuntimeError):
    """起点发布严格闸门阻断。"""


class ChapterGenerationEngine:
    """章节生成引擎"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        from llm_client import get_router
        self.llm_router = get_router()

        effective_rate_limit = config.api_rate_limit
        parallel_info = self.llm_router.get_parallel_info()
        if parallel_info.get("enabled"):
            effective_rate_limit = parallel_info.get("writing_throughput", config.api_rate_limit)
            logger.info(f"多Key并行模式: {parallel_info['writing_keys']}个Key, 总速率 {effective_rate_limit}次/分")

        self.rate_limiter = RateLimiter(rate_limit=effective_rate_limit)
        self.total_tokens_used = 0
        self.quality_results: Dict[int, ChapterQuality] = {}
        self._task_registry = ChapterTaskRegistry()
        self._lifecycles: Dict[str, ChapterLifecycleTracker] = {}
        self._quality_threshold = 60
        self._quality_self_check_threshold = 80
        self._load_quality_threshold()
    
    def _load_quality_threshold(self):
        """从小说配置加载质量阈值"""
        self._quality_threshold, self._quality_self_check_threshold = resolve_quality_thresholds(
            self.config.novel_id,
            fallback=(self._quality_threshold, self._quality_self_check_threshold),
        )

    def _make_task_id(self, novel_id: str, chapter_number: int) -> str:
        return ChapterTaskRegistry.make_task_id(novel_id, chapter_number)

    def _register_task(self, task_id: str, chapter_number: int, novel_id: str):
        self._task_registry.register(task_id, chapter_number, novel_id)

    def _update_task_phase(self, task_id: str, phase: str):
        self._task_registry.update_phase(task_id, phase)

    def _cleanup_task(self, task_id: str):
        self._task_registry.cleanup(task_id)

    @staticmethod
    def _format_character_info(ch: dict) -> str:
        return format_character_info(ch)

    @staticmethod
    def _rule_based_audit(content: str, context: Dict) -> List[Dict]:
        return rule_based_audit(content, context)

    async def _check_plot_repetition(self, outline: str, chapter_number: int, context: Dict) -> List[str]:
        llm_client = self.llm_router.get_client("plot_repetition_check")
        return await check_plot_repetition(
            outline,
            chapter_number,
            context,
            llm_client,
            novel_id=self.config.novel_id,
        )

    def get_active_tasks(self) -> Dict:
        return self._task_registry.snapshot()

    def get_lifecycle(self, task_id: str) -> Optional[Dict]:
        tracker = self._lifecycles.get(task_id)
        return tracker.snapshot() if tracker else None

    async def generate_single_chapter(
        self,
        chapter_number: int,
        novel_id: str,
        retry_count: int = 0,
        quality_feedback: str = ""
    ) -> Optional[Dict]:
        """
        生成单个章节 - Phase Pipeline 架构

        生命周期阶段：
        1. prepare_context: 限流 + 上下文获取 + 清洁 + Planner + 复读检测
        2. generate: AI生成 + 字数自适应补全
        3. rule_audit: 规则审查（可触发rule-feedback重试）
        4. quality_check: 质量评分 + Agent修订 + 自检（可触发quality-feedback重试）
        5. postprocess: NormalizerAgent + 风格润色
        6. save: 持久化 + 记忆更新 + 统计
        """
        task_id = self._make_task_id(novel_id, chapter_number)
        self._register_task(task_id, chapter_number, novel_id)
        tracker = ChapterLifecycleTracker(novel_id, chapter_number)
        self._lifecycles[task_id] = tracker
        retry = retry_count
        feedback = quality_feedback or ""
        artifact_chain = {"plan": None, "candidate": None, "reviewed": None, "manuscript": None}

        try:
            while retry <= self.config.max_retries:
                logger.info(f"[Lifecycle:{task_id}] 开始生成第{chapter_number}章 (retry={retry})...")

                if retry > 0:
                    tracker.set_retry(retry, feedback)

                try:
                    tracker.phase_start("prepare_context")
                    context, rhythm_type = await self._phase_prepare_context(
                        novel_id, chapter_number, task_id
                    )
                    if not context:
                        tracker.phase_fail("prepare_context", "无法获取生成上下文")
                        tracker.finalize(False, "上下文获取失败")
                        return None
                    tracker.phase_complete("prepare_context")
                    plan_artifact = create_artifact(
                        novel_id=novel_id,
                        chapter_number=chapter_number,
                        artifact_type="plan",
                        content=_artifact_plan_content(context, chapter_number),
                        source_refs=_artifact_source_refs(context),
                        prompt_version="chapter_engine_v1",
                        provider="chapter_engine",
                        created_by="chapter_engine",
                        status="approved",
                    )
                    artifact_chain["plan"] = plan_artifact["id"]

                    tracker.phase_start("generate")
                    chapter_data = await self._phase_generate(
                        context, chapter_number, novel_id, task_id, feedback
                    )
                    tracker.phase_complete("generate")
                    candidate_artifact = create_artifact(
                        novel_id=novel_id,
                        chapter_number=chapter_number,
                        artifact_type="candidate",
                        content=chapter_data.get("content", ""),
                        parent_artifact_id=artifact_chain["plan"],
                        parent_relation="generated_from",
                        source_refs=_artifact_source_refs(context),
                        prompt_version="chapter_engine_v1",
                        provider="chapter_engine",
                        created_by="chapter_engine",
                        status="draft",
                    )
                    artifact_chain["candidate"] = candidate_artifact["id"]

                    tracker.phase_start("rule_audit")
                    retry_feedback = self._phase_rule_audit(chapter_data, context, task_id, retry)
                    if retry_feedback:
                        tracker.phase_complete("rule_audit")
                        tracker.set_retry(retry + 1, "规则审查发现严重问题")
                        feedback = retry_feedback
                        retry += 1
                        continue
                    tracker.phase_complete("rule_audit")

                    tracker.phase_start("quality_check")
                    chapter_data, quality, self_check_result, should_retry, retry_feedback = (
                        await self._phase_quality_check(
                            chapter_data, context, chapter_number, task_id, retry
                        )
                    )
                    if quality:
                        tracker.phase_complete("quality_check",
                            overall_score=quality.overall_score,
                            ai_score=quality.ai_score,
                            coherence_score=quality.coherence_score,
                            consistency_score=quality.consistency_score)
                    else:
                        tracker.phase_complete("quality_check")

                    from web.api.services.quality_report_store import save_quality_report
                    save_quality_report(novel_id=novel_id, chapter_id=None, chapter_number=chapter_number, artifact_id=artifact_chain.get("candidate"), quality=quality, chapter_data=chapter_data)
                    if should_retry:
                        score_label = f"{quality.overall_score:.1f}" if quality else "N/A"
                        tracker.set_retry(retry + 1, f"质量不达标(评分{score_label})")
                        feedback = retry_feedback
                        retry += 1
                        continue

                    tracker.phase_start("postprocess")
                    chapter_data = await self._phase_postprocess(
                        chapter_data, context, task_id, rhythm_type, quality
                    )
                    tracker.phase_complete("postprocess")
                    reviewed_artifact = create_artifact(
                        novel_id=novel_id,
                        chapter_number=chapter_number,
                        artifact_type="reviewed_candidate",
                        content=chapter_data.get("content", ""),
                        parent_artifact_id=artifact_chain["candidate"],
                        parent_relation="reviewed_by",
                        source_refs=_artifact_source_refs(context),
                        prompt_version="chapter_engine_v1",
                        provider="chapter_engine",
                        created_by="chapter_engine",
                        status="approved",
                    )
                    artifact_chain["reviewed"] = reviewed_artifact["id"]
                    chapter_data["_artifact_chain"] = artifact_chain

                    tracker.phase_start("save")
                    result = await self._phase_save_and_finalize(
                        chapter_data, novel_id, chapter_number, task_id, self_check_result, quality
                    )
                    tracker.phase_complete("save")
                    tracker.finalize(True)

                    if result:
                        result["lifecycle"] = tracker.snapshot()

                    return result

                except Exception as inner_e:
                    logger.error(f"[Lifecycle:{task_id}] ❌ 第{chapter_number}章生成失败: {inner_e}")
                    tracker.set_retry(retry, str(inner_e))
                    if not (self.config.auto_retry and retry < self.config.max_retries):
                        tracker.finalize(False, str(inner_e))
                        return None
                    logger.info(f"[Lifecycle:{task_id}] 准备重试 ({retry + 1}/{self.config.max_retries})")
                    await asyncio.sleep(2)
                    retry += 1
                    feedback = ""

            tracker.finalize(False, f"超过最大重试次数({self.config.max_retries})")
            return None

        finally:
            self._cleanup_task(task_id)

    async def _phase_prepare_context(
        self, novel_id: str, chapter_number: int, task_id: str
    ) -> tuple:
        await self.rate_limiter.acquire()
        self._update_task_phase(task_id, "rate_limited")

        self._update_task_phase(task_id, "context_fork")
        context = await self._get_generation_context(novel_id, chapter_number)

        if not context:
            logger.error(f"[Lifecycle:{task_id}] 无法获取第{chapter_number}章的上下文")
            return None, None

        novel = context.get('novel', {})
        genre = novel.get('genre', '')
        if genre:
            from web.api.services.genre_profiles import get_genre_profile
            genre_profile = get_genre_profile(genre)
            context['genre_profile'] = genre_profile

        total_chapters = novel.get('target_chapters', 50) if novel else 50
        is_volume_end = False
        if context.get('current_volume'):
            vol = context['current_volume']
            if vol.get('end_chapter') and chapter_number >= vol.get('end_chapter', 0):
                is_volume_end = True
        rhythm_type = detect_chapter_rhythm(chapter_number, total_chapters, is_volume_end)
        context['rhythm_type'] = rhythm_type

        llm_client_for_hygiene = self.llm_router.get_client("context_hygiene")
        context = await ContextHygienePipeline.apply_pipeline(
            context=context,
            chapter_number=chapter_number,
            novel_id=novel_id,
            llm_client=llm_client_for_hygiene
        )
        logger.info(f"[Lifecycle:{task_id}] 上下文卫生管道执行完成")

        try:
            from web.api.services.agents import PlannerAgent
            planner = PlannerAgent(llm_client=self.llm_router.get_client("monitoring"))
            chapter_plan = await planner.plan_chapter(chapter_number, context)
            context['chapter_plan'] = chapter_plan
            logger.info(f"[Lifecycle:{task_id}] PlannerAgent: {chapter_plan.get('chapter_intent', '无意图')}")

            plan_injection = ""
            if chapter_plan.get('reader_experience'):
                plan_injection += f"**读者预期感受**：{chapter_plan['reader_experience']}\n"
            key_scenes = chapter_plan.get('key_scenes', [])
            if key_scenes:
                plan_injection += "**段落创作意图**：\n"
                for ks in key_scenes[:5]:
                    scene_desc = ks.get('scene', '')
                    reaction = ks.get('reader_reaction', '')
                    technique = ks.get('technique', '')
                    if scene_desc:
                        line = f"- {scene_desc}"
                        if reaction:
                            line += f" → 让读者{reaction}"
                        if technique:
                            line += f"（{technique}）"
                        plan_injection += line + "\n"
            if plan_injection:
                context['author_intent_injection'] = plan_injection
        except Exception as e:
            logger.debug(f"PlannerAgent跳过: {e}")

        outline_text = context.get('outline', {}).get('outline', '') if context.get('outline') else ''
        if outline_text:
            try:
                from web.api.services.chapter_result_contract import (
                    build_chapter_plan_contract,
                    format_plan_contract_for_prompt,
                    save_chapter_plan_contract_async,
                )

                chapter_title = (
                    context.get('outline', {}).get('title', f'第{chapter_number}章')
                    if context.get('outline')
                    else f'第{chapter_number}章'
                )
                plan_contract = build_chapter_plan_contract(
                    novel_id=novel_id,
                    chapter_number=chapter_number,
                    title=chapter_title,
                    outline_text=outline_text,
                )
                context["chapter_plan_contract"] = await save_chapter_plan_contract_async(
                    novel_id=novel_id,
                    chapter_number=chapter_number,
                    title=chapter_title,
                    outline_text=outline_text,
                )
                plan_prompt = format_plan_contract_for_prompt(plan_contract)
                if plan_prompt:
                    context["chapter_plan_contract_prompt"] = plan_prompt
                    context["author_intent_injection"] = (
                        (context.get("author_intent_injection", "") + "\n\n" + plan_prompt).strip()
                    )
                logger.info(f"[Lifecycle:{task_id}] 写前章节契约已锁定")
            except Exception as e:
                logger.warning(f"[Lifecycle:{task_id}] 写前章节契约锁定跳过: {e}")

        if outline_text and chapter_number > 5:
            try:
                repetitions = await self._check_plot_repetition(outline_text, chapter_number, context)
                if repetitions:
                    context['plot_repetition_warning'] = (
                        "⚠️ 以下桥段与已有章节相似，请避免复读：\n"
                        + "\n".join(f"- {r}" for r in repetitions)
                    )
                    logger.info(f"[Lifecycle:{task_id}] 桥段复读检测发现{len(repetitions)}个相似桥段")
            except Exception as e:
                logger.warning(f"桥段复读检测异常: {e}")

        from web.api.services.chapter_context_pack import build_story_scale_context_pack
        context_pack = build_story_scale_context_pack(
            context,
            chapter_number=chapter_number,
            chapter_length=self.config.chapter_length,
            strict_publish_gate=getattr(self.config, "strict_publish_gate", False),
            long_serial_mode=getattr(self.config, "long_serial_mode", False),
        )
        context["story_scale_context_pack"] = context_pack["pack_text"]
        context["story_scale_context_pack_meta"] = {
            "mode": context_pack["mode"],
            "label": context_pack["label"],
            "stage": context_pack["stage"],
            "char_count": context_pack["char_count"],
            "total_chapters": context_pack["total_chapters"],
        }
        if getattr(self.config, "long_serial_mode", False):
            context["long_serial_context_pack"] = context_pack["pack_text"]
            context["long_serial_context_pack_meta"] = context["story_scale_context_pack_meta"]
        logger.info(
            f"[Lifecycle:{task_id}] 篇幅感知上下文包已构建: "
            f"mode={context_pack['mode']}, stage={context_pack['stage']}, "
            f"chars={context_pack['char_count']}"
        )

        return context, rhythm_type

    async def _phase_generate(
        self, context: Dict, chapter_number: int, novel_id: str,
        task_id: str, feedback: str
    ) -> Dict:
        self._update_task_phase(task_id, "generating")
        if feedback:
            context['quality_feedback'] = feedback
        chapter_data = await self._call_ai_api(
            novel_id=novel_id,
            chapter_number=chapter_number,
            context=context
        )

        if not chapter_data:
            raise Exception("AI生成失败")

        if context.get("chapter_plan_contract"):
            chapter_data["chapter_plan_contract"] = context["chapter_plan_contract"]

        content = chapter_data.get('content', '')
        min_word_count = int(self.config.chapter_length * 0.8)
        if content and len(content) < min_word_count:
            logger.info(f"[Lifecycle:{task_id}] 字数不足（{len(content)}/{min_word_count}），启动自适应续写")
            try:
                continuation = await self._auto_continue_chapter(
                    content, context, chapter_number, task_id
                )
                if continuation:
                    chapter_data['content'] = content + '\n\n' + continuation
                    chapter_data['word_count'] = len(chapter_data['content'])
                    logger.info(f"[Lifecycle:{task_id}] 续写完成，总字数: {chapter_data['word_count']}")
            except Exception as e:
                logger.warning(f"自适应续写失败: {e}")

        return chapter_data

    def _phase_rule_audit(
        self, chapter_data: Dict, context: Dict, task_id: str, retry: int
    ) -> Optional[str]:
        content = chapter_data.get('content', '')
        if not content:
            return None

        audit_context = dict(context)
        audit_context["chapter_number"] = chapter_data.get("chapter_number")
        audit_context["chapter_title"] = chapter_data.get("title", "")
        rule_issues = self._rule_based_audit(content, audit_context)
        story_scale_issues = [
            i for i in rule_issues
            if i.get("category") == "story_scale_quality"
        ]
        story_scale_meta = (
            audit_context.get("story_scale_context_pack_meta")
            or audit_context.get("long_serial_context_pack_meta")
            or {}
        )
        chapter_data["story_scale_quality"] = {
            "mode": story_scale_meta.get("mode", ""),
            "label": story_scale_meta.get("label", ""),
            "stage": story_scale_meta.get("stage", ""),
            "warning_count": len(story_scale_issues),
            "issues": [
                {
                    "type": issue.get("type", ""),
                    "severity": issue.get("severity", "warning"),
                    "description": issue.get("description", ""),
                    "suggestion": issue.get("suggestion", ""),
                }
                for issue in story_scale_issues[:5]
            ],
        }
        qidian_issues = [
            i for i in rule_issues
            if str(i.get("type", "")).startswith("qidian_")
        ]
        try:
            from web.api.services.qidian_publish_audit import summarize_qidian_publish_risk
            publish_compliance = summarize_qidian_publish_risk(qidian_issues)
            chapter_data["publish_compliance"] = publish_compliance
        except Exception as e:
            logger.warning(f"[Lifecycle:{task_id}] 起点发布风险汇总跳过: {e}")
            publish_compliance = {"status": "REVIEW"}

        integrity_issues = []
        try:
            from web.api.services.manuscript_integrity_audit import (
                audit_candidate_chapter_integrity,
                format_integrity_feedback,
            )

            candidate_number = int(chapter_data.get("chapter_number") or 0) or int(
                audit_context.get("chapter_number") or 0
            )
            existing_chapters = fetch_all(
                """
                SELECT chapter_number, title, content
                FROM chapters
                WHERE novel_id = ? AND chapter_number != ?
                ORDER BY chapter_number
                """,
                (self.config.novel_id, candidate_number),
            )
            integrity_report = audit_candidate_chapter_integrity(
                existing_chapters,
                {
                    "chapter_number": candidate_number,
                    "title": chapter_data.get("title", ""),
                    "content": content,
                },
            )
            integrity_issues = list(integrity_report.get("issues") or [])
            chapter_data["manuscript_integrity"] = {
                "passed": bool(integrity_report.get("passed")),
                "llm_calls": False,
                "content_included": False,
                "summary": integrity_report.get("summary") or {},
                "issues": integrity_issues[:5],
            }
        except Exception as e:
            logger.warning(f"[Lifecycle:{task_id}] 稿件完整性硬审跳过: {e}")

        publish_gate_blocked = (
            getattr(self.config, "strict_publish_gate", False)
            and publish_compliance.get("status") == "BLOCKED"
        )
        critical_rule_issues = [i for i in rule_issues if i.get('severity') == 'critical']
        critical_integrity_issues = [
            i for i in integrity_issues
            if i.get("severity") == "blocker"
        ]
        if critical_integrity_issues and self.config.auto_retry and retry < self.config.max_retries:
            feedback = "【稿件完整性硬审发现机械复读】\n"
            feedback += format_integrity_feedback(critical_integrity_issues)
            feedback += "\n\n请重写本章：必须产生新的场景、冲突、信息增量和章节结果，禁止复用前文段落或标题模板。"
            logger.warning(
                f"[Lifecycle:{task_id}] 稿件完整性硬审发现{len(critical_integrity_issues)}个阻断项，触发retry"
            )
            return feedback
        if critical_rule_issues and self.config.auto_retry and retry < self.config.max_retries:
            feedback = "【章末规则审查发现严重问题】\n"
            for i in critical_rule_issues:
                feedback += f"- {i['description']}\n"
            feedback += "\n请修正以上问题后重新生成。禁止出现上述错误。"
            issue_types = ", ".join(str(i.get("type", "")) for i in critical_rule_issues if i.get("type"))
            logger.warning(
                f"[Lifecycle:{task_id}] 规则审查发现{len(critical_rule_issues)}个严重问题，触发retry: {issue_types}"
            )
            return feedback
        if critical_integrity_issues:
            raise PublishGateBlockedError("稿件完整性硬闸门阻断：章节存在标题或正文机械复读")
        if publish_gate_blocked:
            raise PublishGateBlockedError("起点发布闸门阻断：高危发布风险未通过")
        elif critical_rule_issues:
            issue_types = ", ".join(str(i.get("type", "")) for i in critical_rule_issues if i.get("type"))
            logger.warning(
                f"[Lifecycle:{task_id}] 规则审查发现{len(critical_rule_issues)}个严重问题，但当前配置不自动重试: {issue_types}"
            )
        elif rule_issues:
            logger.info(f"[Lifecycle:{task_id}] 规则审查发现{len(rule_issues)}个问题（无critical），继续流程")

        return None

    async def _phase_quality_check(
        self, chapter_data: Dict, context: Dict, chapter_number: int,
        task_id: str, retry: int
    ) -> tuple:
        self._update_task_phase(task_id, "quality_check")
        quality = None
        self_check_result = None

        if self.config.enable_quality_check:
            quality = await self._check_quality(chapter_data, context, chapter_number)
            self.quality_results[chapter_number] = quality

            critical_issues = [i for i in quality.detailed_issues if getattr(i, 'severity', '') == 'critical']
            if critical_issues and retry < self.config.max_retries:
                logger.info(f"[Lifecycle:{task_id}] 发现{len(critical_issues)}个严重问题，启动Agent协作修订")
                chapter_data = await self._agent_collaborative_revise(
                    chapter_data, context, quality.detailed_issues
                )
                quality = await self._check_quality(chapter_data, context, chapter_number)
                self.quality_results[chapter_number] = quality

            if quality.overall_score < self._quality_threshold and retry < self.config.max_retries:
                logger.warning(
                    f"[Lifecycle:{task_id}] 质量较低({quality.overall_score:.1f})，"
                    f"准备重试 ({retry + 1}/{self.config.max_retries})"
                )
                feedback = (
                    f"【质量反馈】上次生成评分仅{quality.overall_score:.1f}分，需改进：\n"
                    f"- 自然度规则评分（越高越自然）: {quality.ai_score:.1f}/100\n"
                    f"- 连贯性: {quality.coherence_score:.1f}/100\n"
                    f"- 一致性: {quality.consistency_score:.1f}/100\n"
                    f"请特别注意降低AI痕迹、增强情节连贯性、保持角色一致性。"
                )
                return (chapter_data, quality, self_check_result, True, feedback)

            if quality.overall_score < self._quality_self_check_threshold:
                self_check_result = await self._ai_self_check(
                    chapter_data, chapter_number, context
                )

        return (chapter_data, quality, self_check_result, False, "")

    async def _phase_postprocess(
        self, chapter_data: Dict, context: Dict, task_id: str,
        rhythm_type: str, quality
    ) -> Dict:
        try:
            from web.api.services.agents import NormalizerAgent
            normalizer = NormalizerAgent()
            norm_result = await normalizer.normalize(
                chapter_data.get('content', ''),
                target_length=self.config.chapter_length,
                rhythm_type=rhythm_type
            )
            if norm_result.get('was_fixed') and norm_result.get('fixed_content'):
                chapter_data['content'] = norm_result['fixed_content']
                chapter_data['word_count'] = len(norm_result['fixed_content'])
                logger.info(f"[Lifecycle:{task_id}] NormalizerAgent: 修复{len(norm_result.get('issues', []))}个问题")
            elif norm_result.get('issues'):
                logger.debug(f"[Lifecycle:{task_id}] NormalizerAgent: 发现{len(norm_result['issues'])}个问题但无需修复")
        except Exception as e:
            logger.debug(f"NormalizerAgent跳过: {e}")

        try:
            if quality is not None and quality.ai_score < NATURALNESS_POLISH_THRESHOLD:
                from web.api.services.quality_prompts import HUMANIZE_PROMPT
                novel = context.get('novel', {})
                reference_mode = resolve_reference_mode(
                    novel.get('reference_mode'), novel.get('reference_ids')
                )
                ref_style = ""
                if reference_mode != 'off':
                    ref_style = context.get('reference_styles', '') or context.get('reference_style', '')
                if ref_style.startswith('##'):
                    ref_style = ref_style[len('## 参考风格（请模仿以下风格特征创作）\n'):]
                humanize_prompt = HUMANIZE_PROMPT.format(
                    text=chapter_data.get('content', ''),
                    reference_style=ref_style[:800] if ref_style else "自然流畅的网文风格"
                )
                polished = await self.llm_router.async_generate_text(
                    "generation",
                    prompt=humanize_prompt,
                    system_prompt="你是一位经验丰富的网文编辑，擅长让AI生成的文字更像真人写的。",
                    max_tokens=int(self.config.chapter_length * 1.2),
                    temperature=0.3,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
                if polished and len(polished) > len(chapter_data.get('content', '')) * 0.7:
                    chapter_data['content'] = polished
                    chapter_data['word_count'] = len(polished)
                    logger.info(
                        f"[Lifecycle:{task_id}] 风格内化润色完成"
                        f"（自然度规则评分{quality.ai_score:.1f}/100<{NATURALNESS_POLISH_THRESHOLD:.0f}）"
                    )
        except Exception as e:
            logger.debug(f"风格内化润色跳过: {e}")

        return chapter_data

    async def _phase_save_and_finalize(
        self, chapter_data: Dict, novel_id: str, chapter_number: int,
        task_id: str, self_check_result, quality
    ) -> Dict:
        self._update_task_phase(task_id, "saving")

        saved_result = await self._save_chapter(novel_id, chapter_number, chapter_data)
        artifact_chain = chapter_data.get("_artifact_chain") or {}
        if saved_result:
            artifact_chain["manuscript"] = (
                saved_result.get("manuscript_artifact") or {}
            ).get("id")

        if self_check_result:
            await self._save_self_check_result(
                novel_id, chapter_number, self_check_result
            )

        try:
            from web.api.services.narrative_memory import create_longform_memory
            memory = create_longform_memory(novel_id)
            content = chapter_data.get('content', '')
            if content:
                await memory.update_speech_samples(chapter_number, content)
        except Exception as e:
            logger.warning(f"对白样本更新失败: {e}")

        tokens_used = chapter_data.get('tokens_used', 0)
        self.total_tokens_used += tokens_used

        self._update_task_phase(task_id, "completed")
        logger.info(f"[Lifecycle:{task_id}] ✅ 第{chapter_number}章生成成功")

        result = {
            "chapter_number": chapter_number,
            "title": chapter_data.get('title', ''),
            "word_count": chapter_data.get('word_count', 0),
            "quality_score": self.quality_results.get(chapter_number),
            "tokens_used": tokens_used,
            "evidence_chain": {
                "plan_artifact_id": artifact_chain.get("plan"),
                "candidate_artifact_id": artifact_chain.get("candidate"),
                "reviewed_artifact_id": artifact_chain.get("reviewed"),
                "manuscript_artifact_id": artifact_chain.get("manuscript"),
                "error": artifact_chain.get("error"),
            },
        }

        if self_check_result:
            result["self_check"] = self_check_result

        if chapter_data.get("publish_compliance"):
            result["publish_compliance"] = chapter_data["publish_compliance"]

        if chapter_data.get("story_scale_quality"):
            result["story_scale_quality"] = chapter_data["story_scale_quality"]

        if chapter_data.get("manuscript_integrity"):
            result["manuscript_integrity"] = chapter_data["manuscript_integrity"]

        if chapter_data.get("chapter_result_contract"):
            result["chapter_result_contract"] = chapter_data["chapter_result_contract"]

        if chapter_data.get("chapter_plan_contract"):
            result["chapter_plan_contract"] = chapter_data["chapter_plan_contract"]

        return result
    
    async def _get_generation_context(
        self,
        novel_id: str,
        chapter_number: int
    ) -> Optional[Dict]:
        """获取生成上下文（HEMA+ Truth记忆架构）"""
        try:
            novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
            if not novel:
                return None
            novel = dict(novel)
            reference_mode = resolve_reference_mode(novel.get('reference_mode'), novel.get('reference_ids'))
            novel['reference_mode'] = reference_mode
            ref_ids = normalize_reference_ids(novel.get('reference_ids')) if reference_mode == 'manual' else []

            outline = await async_fetch_one(
                "SELECT * FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, chapter_number)
            )

            from web.api.services.narrative_memory import create_longform_memory
            memory = create_longform_memory(novel_id)

            truth_existing = memory.get_all_truth_files()
            if not truth_existing:
                characters = await async_fetch_all("SELECT * FROM characters WHERE novel_id = ?", (novel_id,))
                await memory.init_truth_files(novel, [dict(c) for c in characters])

            memory_context = await memory.build_context(
                chapter_number, include_vector_recall=reference_mode == 'auto'
            )

            reference_styles = ""
            if reference_mode != 'off':
                try:
                    genre = novel.get('genre', '')
                    refs = await search_references_for_generation(
                        genre=genre,
                        reference_ids=ref_ids,
                        limit=3,
                        reference_mode=reference_mode,
                    )
                    total_chapters = novel.get('target_chapters', 50)
                    is_volume_end = False
                    rhythm_type_for_ref = detect_chapter_rhythm(chapter_number, total_chapters, is_volume_end)
                    reference_styles = format_reference_styles(refs, rhythm_type=rhythm_type_for_ref)
                except Exception as e:
                    logger.warning(f"参考风格检索失败: {e}")

            volume_info = None
            vol_row = await async_fetch_one(
                "SELECT * FROM volumes WHERE novel_id = ? AND start_chapter <= ? AND end_chapter >= ?",
                (novel_id, chapter_number, chapter_number)
            )
            if vol_row:
                volume_info = dict(vol_row)

            volume_summary = None
            if volume_info and volume_info.get('volume_number', 0) > 1:
                prev_vol = await async_fetch_one(
                    "SELECT summary FROM volumes WHERE novel_id = ? AND volume_number = ? AND summary IS NOT NULL",
                    (novel_id, volume_info['volume_number'] - 1)
                )
                if prev_vol and prev_vol['summary']:
                    volume_summary = prev_vol['summary']

            story_arcs = []
            arc_rows = await async_fetch_all(
                "SELECT * FROM story_arcs WHERE novel_id = ? AND status = 'active'",
                (novel_id,)
            )
            story_arcs = [dict(r) for r in arc_rows]

            from web.api.services.narrative_memory import TokenBudgetManager
            budget_mgr = TokenBudgetManager(total_budget=128000)

            truth_data = memory_context.get('truth_files', {})
            if outline:
                outline_text = outline.get('outline', '') or outline.get('content', '') or ''
                truth_data['_outline_text'] = outline_text

            formatted = memory.format_truth_files_for_prompt(
                truth_data,
                budget_manager=budget_mgr
            )

            outline_text = ""
            if outline:
                outline_text = outline.get('outline', '') or outline.get('content', '') or ''
            formatted['lorebook_injection'] = formatted.get('lorebook_injection', '')

            episodic = memory_context.get('episodic', {})
            previous_summary = ""
            if episodic.get('far'):
                previous_summary += f"【已完成卷摘要】\n{episodic['far']}\n\n"
            if episodic.get('mid'):
                previous_summary += f"【中期记忆】\n{episodic['mid']}\n\n"
            if episodic.get('recent'):
                previous_summary += f"【近期章节摘要】\n{episodic['recent']}"
            previous_summary = budget_mgr.allocate('previous_summary', previous_summary)

            if chapter_number > 5:
                try:
                    lookback = min(20, chapter_number - 1)
                    mid_chapters = await async_fetch_all(
                        "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? AND chapter_number < ? AND chapter_number >= ? ORDER BY chapter_number DESC LIMIT 10",
                        (novel_id, chapter_number, chapter_number - lookback)
                    )
                    if mid_chapters:
                        mid_chapters = [dict(r) for r in mid_chapters]
                        collapsed = ContextHygienePipeline.run_collapse(mid_chapters, limit=8)
                        if collapsed:
                            previous_summary += f"\n\n【紧邻前文压缩】\n{collapsed}"
                except Exception as e:
                    logger.warning(f"操作失败: {e}")

            prev_chapter_excerpt = ""
            if chapter_number > 1:
                try:
                    from web.database import fetch_one
                    prev_ch = await async_fetch_one(
                        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ? ORDER BY chapter_number DESC LIMIT 1",
                        (novel_id, chapter_number - 1)
                    )
                    if prev_ch and prev_ch.get('content'):
                        content = prev_ch['content']
                        excerpt_len = min(800, len(content))
                        prev_chapter_excerpt = content[-excerpt_len:] if len(content) > excerpt_len else content
                except Exception as e:
                    logger.warning(f"获取前文原文片段失败: {e}")

            return {
                "novel": novel,
                "outline": dict(outline) if outline else None,
                "characters": [],
                "previous_summary": previous_summary,
                "memories": [],
                "volume_info": volume_info,
                "volume_summary": volume_summary,
                "story_arcs": story_arcs,
                "reference_styles": reference_styles,
                "prev_chapter_excerpt": prev_chapter_excerpt,
                "foreshadowing_reminder": formatted.get('foreshadowing_reminder', ''),
                "character_states_text": formatted.get('characters_info', ''),
                "compact_memory": budget_mgr.allocate('compact_memory', memory_context.get('compact', '')),
                "resource_constraints": formatted.get('resource_constraints', ''),
                "emotional_direction": formatted.get('emotional_direction', ''),
                "main_promise_check": formatted.get('main_promise_check', ''),
                "world_setting_enhanced": formatted.get('world_setting_enhanced', ''),
                "vector_recall": memory_context.get('vector_recall', '') if reference_mode == 'auto' else '',
                "truth_files": memory_context.get('truth_files', {}),
                "budget_report": budget_mgr.get_report(),
            }
        except Exception as e:
            logger.error(f"获取生成上下文失败: {e}")
            return None

    async def _get_previous_summary(
        self,
        novel_id: str,
        current_chapter: int
    ) -> str:
        """获取前文章节摘要"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                context_window = self.config.context_window if hasattr(self.config, 'context_window') else 3
                
                cursor.execute("""
                    SELECT chapter_number, title, content
                    FROM chapters
                    WHERE novel_id = ? AND chapter_number < ?
                    ORDER BY chapter_number DESC
                    LIMIT ?
                """, (novel_id, current_chapter, context_window))
                
                chapters = cursor.fetchall()
            
            if not chapters:
                return "这是第一章，无需前文上下文。"
            
            summaries = []
            for ch in reversed(chapters):
                content_preview = ch['content'][:300] if ch['content'] else ''
                summaries.append(
                    f"第{ch['chapter_number']}章《{ch['title']}》：{content_preview}..."
                )
            
            return "\n\n".join(summaries)
        except Exception as e:
            logger.error(f"获取前文摘要失败: {e}")
            return "这是第一章，无需前文上下文。"

    async def _auto_continue_chapter(
        self,
        existing_content: str,
        context: Dict,
        chapter_number: int,
        task_id: str
    ) -> Optional[str]:
        """字数不足时自适应续写章节"""
        target_length = self.config.chapter_length
        current_length = len(existing_content)
        needed = target_length - current_length

        if needed < 200:
            return None

        rhythm_type = context.get('rhythm_type', 'transition')
        last_500 = existing_content[-500:] if len(existing_content) > 500 else existing_content

        # 传统文学书模式结尾文体（ending_style 非空=传统文学书模式，空=网文模式走原逻辑）
        ending_style = ''
        novel_ctx = context.get('novel', {})
        if isinstance(novel_ctx, dict):
            ending_style = novel_ctx.get('ending_style', '') or ''

        if ending_style:
            # 传统文学书模式：续写遵循用户描述的文体，LLM 理解执行，系统不固定死具体文体
            prompt = f"""请续写以下章节内容。当前章节字数不足，需要再写约{needed}字。

**重要规则（传统文学书模式）**：
1. 必须从上文最后一个场景自然延续，不能重复已写内容
2. 续写部分必须推进剧情，不能只是情绪渲染
3. **严格遵循用户指定的结尾文体**：{ending_style}
4. 节奏类型：{rhythm_type}，续写要符合该节奏的情绪曲线
5. 禁止使用AI痕迹词（心中一紧、嘴角微微上扬、深吸一口气等）

**上文末尾**：
{last_500}

请直接续写正文，不要加标题或分隔符："""
        else:
            # 网文模式（原逻辑，保持不变）
            prompt = f"""请续写以下章节内容。当前章节字数不足，需要再写约{needed}字。

**重要规则**：
1. 必须从上文最后一个场景自然延续，不能重复已写内容
2. 续写部分必须推进剧情，不能只是情绪渲染
3. 章尾必须留下钩子（悬念/危机/新信息）
4. 节奏类型：{rhythm_type}，续写要符合该节奏的情绪曲线
5. 禁止使用AI痕迹词（心中一紧、嘴角微微上扬、深吸一口气等）

**上文末尾**：
{last_500}

请直接续写正文，不要加标题或分隔符："""

        try:
            llm_client = self.llm_router.get_client("writing")
            continuation = await llm_client.async_generate_text(
                prompt=prompt,
                max_tokens=min(needed + 500, 3000),
                temperature=0.85,
                affinity_key=f"novel_{self.config.novel_id}"
            )
            if continuation and len(continuation.strip()) > 100:
                return continuation.strip()
        except Exception as e:
            logger.warning(f"续写API调用失败: {e}")

        return None

    async def _call_ai_api(
        self,
        novel_id: str,
        chapter_number: int,
        context: Dict
    ) -> Optional[Dict]:
        """调用AI API生成章节 - 使用PromptAssembler管道架构"""
        try:
            outline_text = context['outline']['outline'] if context['outline'] else ''
            characters_info = context.get('character_states_text', '')
            if not characters_info:
                characters_info = "\n".join([
                    self._format_character_info(ch) for ch in context.get('characters', [])[:5]
                ])
            
            volume_context = ""
            if context.get('volume_info'):
                vol = context['volume_info']
                volume_context = f"\n【当前卷信息】\n卷名：{vol.get('title', '')}\n卷大纲：{vol.get('outline', '')}\n"
                # 纪实模式：卷级结构化设定（3字段非空才拼，网文卷为空字符串走原逻辑）
                core_pos = vol.get('core_positioning', '') or ''
                story_types = vol.get('story_types', '') or ''
                vol_theme = vol.get('volume_theme', '') or ''
                if core_pos or story_types or vol_theme:
                    volume_context += "\n【卷级结构化设定（纪实模式专用）】\n"
                    if core_pos:
                        volume_context += f"卷定位：{core_pos}\n"
                    if story_types:
                        volume_context += f"案例类型：{story_types}\n"
                    if vol_theme:
                        volume_context += f"卷主旨：{vol_theme}\n"
            
            if context.get('volume_summary'):
                volume_context += f"\n【上一卷摘要】\n{context['volume_summary']}\n"
            
            story_arcs_info = ""
            if context.get('story_arcs'):
                arcs = [f"- {arc['arc_name']}（{arc.get('arc_type', '主线')}）：{arc.get('description', '')}" for arc in context['story_arcs'][:5]]
                story_arcs_info = "\n【活跃故事线】\n" + "\n".join(arcs) + "\n"
            
            reference_mode = resolve_reference_mode(
                context['novel'].get('reference_mode'), context['novel'].get('reference_ids')
            )
            reference_style = ""
            if reference_mode != 'off' and context.get('reference_styles'):
                reference_style = "## 参考风格（请模仿以下风格特征创作）\n" + context['reference_styles']

            style_anchor_from_prev = ""
            if context.get('prev_chapter_excerpt'):
                excerpt = context['prev_chapter_excerpt']
                style_anchor_from_prev = (
                    "\n## ⚠️ 风格锚定（必须严格保持与以下前文一致的写作风格）\n"
                    "以下是本书上一章的结尾段落。你的续写必须在语言风格、句式节奏、\n"
                    "描写方式、对话风格上与这段文字保持高度一致，不能出现任何风格跳跃：\n\n"
                    f"> {excerpt}\n\n"
                    "⚠️ 关键要求：你的写作风格、用词习惯、叙述视角必须与上述段落完全一致！\n"
                )
            
            genre = context['novel'].get('genre', '玄幻')
            chapter_title = context['outline'].get('title', f'第{chapter_number}章') if context['outline'] else f'第{chapter_number}章'
            
            total_chapters = context['novel'].get('target_chapters', 50) or 50
            is_volume_end = False
            if context.get('volume_info'):
                vol = context['volume_info']
                if vol.get('end_chapter') and chapter_number >= vol['end_chapter']:
                    is_volume_end = True
            is_volume_start = False
            if context.get('volume_info'):
                vol = context['volume_info']
                if vol.get('start_chapter') and chapter_number <= vol['start_chapter']:
                    is_volume_start = True
            
            foreshadowing_reminder = context.get('foreshadowing_reminder', '')
            character_states = context.get('character_states_text', '')
            main_promise_check = context.get('main_promise_check', '')
            story_scale_context_pack = (
                context.get('story_scale_context_pack', '')
                or context.get('long_serial_context_pack', '')
            )
            if story_scale_context_pack:
                main_promise_check = (
                    story_scale_context_pack
                    + ("\n\n" + main_promise_check if main_promise_check else "")
                )
            
            writing_style = context['novel'].get('writing_style', '')
            custom_rules = context['novel'].get('custom_rules', '')
            thrill_density = context['novel'].get('thrill_density', '')
            # 纪实模式结尾文体（ending_style 非空=纪实模式隐式开关，空=网文模式走原逻辑）
            ending_style = context['novel'].get('ending_style', '') or ''
            volume_number = 0
            if context.get('volume_info'):
                volume_number = context['volume_info'].get('volume_number', 0) or 0

            assembled = PromptAssembler.assemble_chapter_prompt(
                chapter_num=chapter_number,
                chapter_title=chapter_title,
                genre=genre,
                world_setting=context['novel'].get('world_setting', '') or context['novel'].get('description', '暂无'),
                outline=outline_text or '自由发挥',
                characters_info=characters_info or '暂无角色设定',
                previous_summary=context['previous_summary'],
                reference_style=reference_style,
                volume_context=volume_context,
                story_arcs_info=story_arcs_info,
                word_count=self.config.chapter_length,
                total_chapters=total_chapters,
                is_volume_end=is_volume_end,
                is_volume_start=is_volume_start,
                foreshadowing_reminder=foreshadowing_reminder,
                character_states=character_states,
                writing_style=writing_style,
                custom_rules=custom_rules,
                thrill_density=thrill_density,
                compact_memory=context.get('compact_memory', ''),
                resource_constraints=context.get('resource_constraints', ''),
                emotional_direction=context.get('author_intent_injection', '') + context.get('emotional_direction', ''),
                main_promise_check=main_promise_check,
                world_setting_enhanced=context.get('world_setting_enhanced', ''),
                plot_repetition_warning=context.get('plot_repetition_warning', ''),
                style_anchor_from_prev=style_anchor_from_prev,
                ending_style=ending_style,
                concept_cards=context.get('concept_cards') or context['novel'].get('concept_cards', ''),
                volume_number=volume_number,
            )
            
            prompt = assembled['full_prompt']
            system_prompt = assembled['system_prompt']
            
            logger.info(f"Prompt组装完成: 稳定前缀={len(assembled['static_prefix'])}字, "
                       f"动态区={len(assembled['dynamic_zone'])}字, "
                       f"预估Token={assembled['sections']['estimated_tokens']}")
            
            llm_client = self.llm_router.get_client("chapter_generation")
            
            content = await llm_client.async_generate_text(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=self.config.creativity,
                max_tokens=self.config.chapter_length * 2,
                affinity_key=f"novel_{self.config.novel_id}"
            )
            
            if not content:
                logger.error("AI返回为空")
                return None
            
            tokens_used = len(content)
            
            title = chapter_title if chapter_title != f'第{chapter_number}章' else f"第{chapter_number}章"
            if '\n' in content:
                lines = content.split('\n')
                first_line = lines[0].strip()
                if first_line and 1 < len(first_line) < 50:
                    if title == f"第{chapter_number}章":
                        title = first_line
                    content = '\n'.join(lines[1:])
            
            content = content.strip()
            if not content:
                logger.error("AI返回内容为空（去除首行后）")
                return None
            
            word_count = len(content)
            
            return {
                "title": title,
                "content": content,
                "word_count": word_count,
                "tokens_used": tokens_used,
                "chapter_number": chapter_number
            }
        
        except Exception as e:
            logger.error(f"AI API调用失败: {e}")
            return None
    
    async def _check_quality(
        self,
        chapter_data: Dict,
        context: Dict,
        chapter_number: int = 0
    ) -> ChapterQuality:
        """质量检查 - 规则评分版（百分制，越高越好，非检测概率）。"""
        content = chapter_data.get('content', '')
        word_count = chapter_data.get('word_count', 0)
        
        ai_indicators = [
            '首先', '其次', '最后', '总之', '综上所述', '总而言之',
            '值得注意的是', '显而易见', '毫无疑问', '值得一提的是',
            '不禁', '竟然', '居然', '心中暗想', '暗自思忖',
            '与此同时', '话分两头', '且说', '话说回来'
        ]
        ai_count = sum(1 for indicator in ai_indicators if indicator in content)
        ai_score = max(0, 100 - (ai_count * 10))
        
        template_patterns = [
            '嘴角微微上扬', '眼中闪过一丝',
            '心中一震', '倒吸一口凉气',
            '话音刚落', '话音未落'
        ]
        template_count = sum(1 for p in template_patterns if p in content)
        if template_count > 3:
            ai_score = max(0, ai_score - 15)
        
        coherence_score = self._calc_coherence(content, context)
        
        consistency_score = self._calc_consistency(content, context)
        
        has_change = any(kw in content for kw in [
            '突然', '然而', '但是', '可是', '不料', '谁知',
            '就在这时', '就在此刻', '就在此时'
        ])
        has_hook = any(kw in content[-500:] for kw in [
            '？', '！', '……', '——', '却不知道', '并不知道',
            '殊不知', '谁能想到', '然而', '但是', '就在'
        ])
        
        serial_quality_bonus = 0
        if has_change:
            serial_quality_bonus += 5
        if has_hook:
            serial_quality_bonus += 5
        if word_count >= self.config.chapter_length * 0.8:
            serial_quality_bonus += 5
        
        overall_score = (ai_score * 0.3 + coherence_score * 0.2 + consistency_score * 0.2 + 
                        min(100, serial_quality_bonus * 5 + 60) * 0.3)
        
        issues = []
        if word_count < self.config.chapter_length * 0.7:
            issues.append(f"字数不足（{word_count}/{self.config.chapter_length}）")
        if ai_score < NATURALNESS_POLISH_THRESHOLD:
            issues.append("AI感较强，建议人工润色")
        if not has_change:
            issues.append("章节缺乏变化点，可能读起来平淡")
        if not has_hook:
            issues.append("章尾缺少钩子，读者可能没有继续读的动力")
        if template_count > 5:
            issues.append("模板化表达过多，建议增加个性化描写")
        if coherence_score < 70:
            issues.append("章节连贯性不足，前后文衔接可能有问题")
        if consistency_score < 70:
            issues.append("角色行为一致性不足，可能偏离角色设定")

        truth_files = context.get('truth_files', {})
        detailed_issues = []

        character_matrix = truth_files.get('character_matrix', {})
        characters = character_matrix.get('characters', [])

        try:
            from web.api.services.chapter_character_audit import audit_character_consistency
            novel_id_ctx = context.get('novel', {}).get('id', '')
            char_audit_issues = audit_character_consistency(content, context, novel_id_ctx)
            for cai in char_audit_issues:
                cat = "characterization"
                subcat = cai.get("type", "character_inconsistency")
                sev = cai.get("severity", "warning")
                desc = cai.get("description", "")
                ev = cai.get("evidence", "")
                sug = cai.get("suggestion", "")
                detailed_issues.append(QualityIssue(
                    category=cat,
                    subcategory=subcat,
                    severity=sev,
                    description=desc,
                    evidence=ev,
                    suggestion=sug,
                ))
                if sev == "critical":
                    issues.append(desc)
                elif sev == "warning":
                    issues.append(f"[人物审计] {desc}")
        except Exception as e:
            logger.warning(f"人物一致性审计跳过: {e}")

        resource_ledger = truth_files.get('resource_ledger', {})
        consumed = [it for it in resource_ledger.get('items', []) if it.get('status') == '已消耗']
        resource_warnings = []
        for it in consumed:
            item_name = it.get('name', '')
            if item_name and len(item_name) >= 3:
                use_patterns = [f'拿出{item_name[:3]}', f'取出{item_name[:3]}', f'使用{item_name[:3]}']
                if any(p in content for p in use_patterns):
                    resource_warnings.append(item_name[:6])
                    evidence = _extract_evidence(content, item_name[:3], 50)
                    detailed_issues.append(QualityIssue(
                        category="factual",
                        subcategory="resource_contradiction",
                        severity="critical",
                        description=f"使用了已消耗物品「{item_name}」",
                        evidence=evidence,
                        suggestion=f"移除对{item_name}的使用，或修改其状态为持有"
                    ))
        if resource_warnings:
            issues.append(f"资源矛盾：使用了已消耗物品（{'、'.join(resource_warnings[:3])}）")

        pending_hooks = truth_files.get('pending_hooks', {})
        must_hooks = [h for h in pending_hooks.get('hooks', [])
                      if h.get('urgency') == '必须回收' and h.get('status') in ('planted', 'active')]
        if must_hooks:
            any_advanced = any(h.get('description', '')[:10] in content for h in must_hooks[:3])
            if not any_advanced:
                issues.append(f"有{len(must_hooks)}个必须回收的伏笔未在本章推进")
                for h in must_hooks[:3]:
                    detailed_issues.append(QualityIssue(
                        category="plot",
                        subcategory="foreshadowing_neglect",
                        severity="warning",
                        description=f"必须回收的伏笔未推进：{h.get('description', '')[:20]}",
                        evidence=h.get('seed_excerpt', '')[:60],
                        suggestion=f"在本章中回应或推进此伏笔"
                    ))

        abandoned_hooks = [h for h in pending_hooks.get('hooks', [])
                          if h.get('status') == 'abandoned']
        if len(abandoned_hooks) > 3:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="subplot_fracture",
                severity="info",
                description=f"有{len(abandoned_hooks)}个伏笔被放弃，可能造成副线断裂",
                evidence="",
                suggestion="检查是否有需要回收的副线"
            ))

        world_state = truth_files.get('world_state', {})
        core_rules = world_state.get('core_rules', [])
        if core_rules:
            rule_violations = []
            violation_patterns = ['无视', '打破', '违反', '违背', '突破限制']
            for rule in core_rules[:3]:
                if rule and len(rule) >= 4:
                    if any(vp in content and rule[:4] in content for vp in violation_patterns):
                        rule_violations.append(rule[:10])
                        evidence = _extract_evidence(content, rule[:4], 50)
                        detailed_issues.append(QualityIssue(
                            category="world_rule",
                            subcategory="rule_violation",
                            severity="critical",
                            description=f"世界规则可能被违反：{rule[:20]}",
                            evidence=evidence,
                            suggestion=f"确保角色行为符合世界规则「{rule[:20]}」"
                        ))
            if rule_violations:
                issues.append(f"世界规则可能被违反：{'、'.join(rule_violations)}")

        trajectory = truth_files.get('emotional_trajectory', {})
        tone_history = trajectory.get('tone_history', [])
        if len(tone_history) >= 2:
            prev_tone = tone_history[-1].get('tone', '')
            prev_tension = tone_history[-1].get('tension', 5)
            if prev_tone:
                calm_keywords = ['轻松', '温馨', '平静', '日常', '欢乐']
                intense_keywords = ['紧张', '绝望', '恐惧', '悲壮', '压抑', '愤怒']
                prev_calm = any(k in prev_tone for k in calm_keywords)
                prev_intense = any(k in prev_tone for k in intense_keywords)
                if prev_calm and prev_tension <= 3:
                    sudden_intense_words = ['突然', '猛然', '骤然', '一瞬间']
                    extreme_emotion_words = ['绝望', '崩溃', '恐惧', '死亡', '毁灭']
                    has_sudden = any(w in content[:len(content)//2] for w in sudden_intense_words)
                    has_extreme = any(w in content[:len(content)//2] for w in extreme_emotion_words)
                    if has_extreme and not has_sudden:
                        evidence = _extract_evidence(content, extreme_emotion_words[0] if any(w in content for w in extreme_emotion_words) else '', 50)
                        detailed_issues.append(QualityIssue(
                            category="characterization",
                            subcategory="tone_discontinuity",
                            severity="warning",
                            description=f"基调突变：前章基调「{prev_tone}」，本章突然出现极端情感",
                            evidence=evidence,
                            suggestion="增加过渡段落，使情感变化更自然"
                        ))

        pacing_score = trajectory.get('pacing_score', 5.0)
        if pacing_score < 3.0:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="pacing_monotony",
                severity="info",
                description=f"节奏评分偏低（{pacing_score}/10），可能节奏过慢",
                evidence="",
                suggestion="增加冲突、转折或新信息来提升节奏"
            ))
        elif pacing_score > 9.0:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="pacing_monotony",
                severity="info",
                description=f"节奏评分偏高（{pacing_score}/10），可能节奏过紧",
                evidence="",
                suggestion="增加喘息空间，让读者消化前文"
            ))
        
        timeline_issues = _check_timeline_consistency(content, truth_files, chapter_number)
        for ti in timeline_issues:
            detailed_issues.append(ti)
            if ti.severity == 'critical':
                issues.append(ti.description)

        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, TemporalConflictAnalyzer, ensure_tkg_table
            )
            ensure_tkg_table()
            novel_id = context.get('novel', {}).get('id', '')
            if novel_id:
                tkg = TemporalKnowledgeGraph(novel_id)
                tca = TemporalConflictAnalyzer(tkg, truth_files)
                tca_conflicts = tca.analyze()
                for conflict in tca_conflicts[:5]:
                    detailed_issues.append(QualityIssue(
                        category="timeline",
                        subcategory=conflict.get("type", "tkg_conflict"),
                        severity=conflict.get("severity", "warning"),
                        description=conflict.get("description", ""),
                        evidence="",
                        suggestion=conflict.get("suggestion", ""),
                    ))
                    if conflict.get("severity") == "critical":
                        issues.append(conflict.get("description", ""))
        except Exception as e:
            logger.warning(f"TCA冲突检测失败（不影响生成）: {e}")

        hook_keywords = ['？', '！', '……', '——', '却不知道', '并不知道', '殊不知', '谁能想到', '然而', '但是', '就在', '暗藏', '隐秘']
        hook_count = sum(1 for kw in hook_keywords if kw in content[-500:])
        hook_density = min(1.0, hook_count / 6.0)

        genre_profile = context.get('genre_profile', {})
        genre_cool_keywords = genre_profile.get('cool_point_types', [])
        cool_point_keywords = genre_cool_keywords or ['突破', '升级', '觉醒', '逆袭', '打脸', '获宝', '夺宝', '击败', '碾压', '震惊全场', '实力暴涨', '一剑斩杀']
        cool_count = sum(1 for kw in cool_point_keywords if kw in content)
        cool_point_density = min(1.0, cool_count / 3.0)

        micro_payoff_count = 0
        resolved_hooks = [h for h in pending_hooks.get('hooks', []) if h.get('status') == 'resolved' and h.get('planted_chapter', 0) >= chapter_number - 5]
        micro_payoff_count = len(resolved_hooks)

        debt_count = len([h for h in pending_hooks.get('hooks', []) if h.get('status') in ('planted', 'active')])

        readability_score = int(
            hook_density * 30 +
            cool_point_density * 25 +
            min(micro_payoff_count, 3) / 3 * 20 +
            max(0, 1 - debt_count / 10) * 25
        )

        readability = {
            "hook_density": round(hook_density, 2),
            "cool_point_density": round(cool_point_density, 2),
            "micro_payoff_count": micro_payoff_count,
            "debt_count": debt_count,
            "readability_score": readability_score
        }

        if readability_score < 40:
            issues.append(f"追读力偏低（{readability_score}/100），建议增加钩子或爽点")

        from web.api.services.anti_slop import AntiSlopChecker
        from web.api.services.quality_prompts import detect_chapter_rhythm
        genre = context.get('novel', {}).get('genre', '') or context.get('genre_profile', {}).get('name', '')
        rhythm_type = context.get('rhythm_type', 'transition')
        novel = context.get('novel', {})
        reference_mode = resolve_reference_mode(
            novel.get('reference_mode'), novel.get('reference_ids')
        )
        ref_ids = normalize_reference_ids(novel.get('reference_ids')) if reference_mode == 'manual' else []
        slop_checker = AntiSlopChecker(genre=genre, rhythm_type=rhythm_type, reference_ids=ref_ids)
        slop_issues = slop_checker.check(content, context)
        slop_score = slop_checker.get_slop_score(content, context)
        for si in slop_issues:
            detailed_issues.append(QualityIssue(
                category="characterization" if "show_dont_tell" in si.get("type", "") else "factual",
                subcategory=si.get("type", "slop_unknown"),
                severity=si.get("severity", "info"),
                description=si.get("description", ""),
                evidence=si.get("evidence", ""),
                suggestion=si.get("suggestion", "")
            ))
        if slop_score > 0:
            ai_score = max(0, ai_score - slop_score)
            if slop_score > 10:
                issues.append(f"AI痕迹较重（Anti-Slop扣{slop_score:.0f}分），建议润色")

        # 外部AI检测（可选，需配置API Key）
        enable_ai_detection = getattr(self.config, 'enable_ai_detection', False)
        if enable_ai_detection:
            try:
                from web.api.services.ai_detector import AIDetector, AntiDetectionRewriter
                detector_config = {
                    "gptzero_api_key": getattr(self.config, 'gptzero_api_key', ''),
                    "zerogpt_api_key": getattr(self.config, 'zerogpt_api_key', ''),
                    "originality_api_key": getattr(self.config, 'originality_api_key', ''),
                }
                detector = AIDetector(detector_config)
                detection_result = await detector.detect(content)
                if detection_result.is_ai and detection_result.ai_probability > 0.5:
                    ai_score = max(0, ai_score - int(detection_result.ai_probability * 15))
                    issues.append(f"外部AI检测：AI概率{detection_result.ai_probability:.0%}（{detection_result.provider}）")
                    detailed_issues.append(QualityIssue(
                        category="factual",
                        subcategory="ai_detection_external",
                        severity="warning",
                        description=f"外部AI检测判定为AI生成（概率{detection_result.ai_probability:.0%}，提供商：{detection_result.provider}）",
                        evidence=f"检测详情：{detection_result.details}",
                        suggestion="建议使用反检测改写管线降低AI痕迹"
                    ))
            except Exception as e:
                logger.debug(f"外部AI检测跳过: {e}")

        return ChapterQuality(
            ai_score=ai_score,
            coherence_score=coherence_score,
            consistency_score=consistency_score,
            overall_score=overall_score,
            issues=issues,
            detailed_issues=detailed_issues,
            readability=readability
        )

    @staticmethod
    def _calc_coherence(content: str, context: Dict) -> float:
        return calc_coherence(content, context)

    @staticmethod
    def _calc_consistency(content: str, context: Dict) -> float:
        return calc_consistency(content, context)
    
    async def _save_chapter(
        self,
        novel_id: str,
        chapter_number: int,
        chapter_data: Dict
    ):
        """保存章节到数据库"""
        try:
            from web.api.services.chapter_write_service import save_chapter_content_async

            saved_result = await save_chapter_content_async(
                novel_id=novel_id,
                chapter_number=chapter_number,
                title=chapter_data["title"],
                content=chapter_data["content"],
                word_count=chapter_data["word_count"],
                artifact_parent_id=(chapter_data.get("_artifact_chain") or {}).get("reviewed"),
                artifact_source_refs={"source": "chapter_engine"},
            )
            if saved_result.get("chapter_result_contract"):
                chapter_data["chapter_result_contract"] = saved_result["chapter_result_contract"]
            logger.info(f"第{chapter_number}章已保存到数据库")

            try:
                from web.api.services.narrative_memory import create_longform_memory
                memory = create_longform_memory(novel_id)
                await memory.post_chapter_update(chapter_number, chapter_data['content'])
            except Exception as me:
                logger.warning(f"记忆系统更新失败，回退到旧逻辑: {me}")
                self._extract_character_states(novel_id, chapter_number, chapter_data['content'])
                self._extract_foreshadowing(novel_id, chapter_number, chapter_data['content'])
                self._extract_dynamic_states(novel_id, chapter_number, chapter_data['content'])
            return saved_result
        except Exception as e:
            logger.error(f"保存章节失败: {e}")
            raise

    @staticmethod
    def _extract_character_states(novel_id: str, chapter_number: int, content: str):
        extract_character_states(novel_id, chapter_number, content)

    @staticmethod
    def _extract_foreshadowing(novel_id: str, chapter_number: int, content: str):
        extract_foreshadowing(novel_id, chapter_number, content)

    @staticmethod
    def _extract_dynamic_states(novel_id: str, chapter_number: int, content: str):
        extract_dynamic_character_states(novel_id, chapter_number, content)
    
    async def _agent_collaborative_revise(self, chapter_data: Dict, context: Dict, issues: list) -> Dict:
        from web.api.services.agents import CriticAgent, EditorAgent, VerifierAgent
        from web.api.services.chapter_engine import apply_patches

        content = chapter_data.get('content', '')
        if not content:
            return chapter_data

        critic = CriticAgent(llm_client=self.llm_router.get_client("critic_evaluation"))
        editor = EditorAgent(llm_client=self.llm_router.get_client("editor_agent"))
        verifier = VerifierAgent(llm_client=self.llm_router.get_client("verifier_check"))

        critic_issues = await critic.evaluate(content, context)
        all_issues = list(issues) + critic_issues

        patches = await editor.generate_patches(content, all_issues)
        if not patches:
            logger.info("Agent协作修订：Editor未生成Patch，跳过修订")
            return chapter_data

        result = apply_patches(content, patches)
        if not result.applied_patches:
            logger.info("Agent协作修订：所有Patch匹配失败，跳过修订")
            return chapter_data

        verification = await verifier.verify(content, result.patched_content, result.applied_patches, all_issues)
        if verification.get('verified', True):
            chapter_data['content'] = result.patched_content
            chapter_data['word_count'] = len(result.patched_content)
            logger.info(f"Agent协作修订完成：应用{len(result.applied_patches)}个Patch，验证通过")
            try:
                from web.api.services.narrative_memory import create_longform_memory
                novel_id = context.get('novel', {}).get('id', '')
                if novel_id:
                    memory = create_longform_memory(novel_id)
                    chapter_num = context.get('chapter_number', 1)
                    memory.record_revision(chapter_num, result.applied_patches, mode="agent_collaborative")
            except Exception as e:
                logger.warning(f"修订记忆记录失败: {e}")
        else:
            logger.warning(f"Agent协作修订验证未通过：{verification.get('assessment', '')}")

        return chapter_data

    async def _ai_self_check(
        self,
        chapter_data: Dict,
        chapter_number: int,
        context: Dict
    ) -> Optional[Dict]:
        """AI深度自检 - 证据驱动判定版（Verification Agent）"""
        try:
            content = chapter_data.get('content', '')
            novel_ctx = context.get('novel', {})
            genre = novel_ctx.get('genre', '玄幻')
            
            assembled = PromptAssembler.assemble_self_check_prompt(
                content=content,
                chapter_num=chapter_number,
                genre=genre,
                writing_style=novel_ctx.get('writing_style', ''),
                ending_style=novel_ctx.get('ending_style', ''),
                total_chapters=novel_ctx.get('target_chapters', 0) or 0,
            )
            
            llm_client = self.llm_router.get_client("self_check")
            
            check_result = await llm_client.async_generate_text(
                prompt=assembled['full_prompt'],
                system_prompt=assembled['system_prompt'],
                max_tokens=2000,
                temperature=0.3,
                affinity_key=f"novel_{self.config.novel_id}"
            )
            
            if not check_result:
                return None
            
            fail_count = check_result.count("FAIL")
            partial_count = check_result.count("PARTIAL")
            pass_count = check_result.count("PASS")
            
            if "综合判定" in check_result:
                if "FAIL" in check_result.split("综合判定")[1][:50]:
                    overall_rating = "FAIL"
                elif "PARTIAL" in check_result.split("综合判定")[1][:50]:
                    overall_rating = "PARTIAL"
                else:
                    overall_rating = "PASS"
            else:
                if fail_count >= 3:
                    overall_rating = "FAIL"
                elif fail_count >= 1 or partial_count >= 3:
                    overall_rating = "PARTIAL"
                else:
                    overall_rating = "PASS"
            
            return {
                "chapter_number": chapter_number,
                "check_result": check_result,
                "overall_rating": overall_rating,
                "fail_count": fail_count,
                "partial_count": partial_count,
                "pass_count": pass_count,
                "checked_at": datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.warning(f"AI自检失败（不影响生成）: {e}")
            return None
    
    async def _save_self_check_result(
        self,
        novel_id: str,
        chapter_number: int,
        self_check: Dict
    ):
        """保存自检结果到数据库"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                import json as json_lib
                cursor.execute("""
                    SELECT id FROM chapters 
                    WHERE novel_id = ? AND chapter_number = ?
                """, (novel_id, chapter_number))
                chapter = cursor.fetchone()
                
                if not chapter:
                    return
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chapter_self_checks (
                        id TEXT PRIMARY KEY,
                        novel_id TEXT NOT NULL,
                        chapter_number INTEGER NOT NULL,
                        check_result TEXT,
                        overall_rating TEXT,
                        checked_at TEXT,
                        FOREIGN KEY (novel_id) REFERENCES novels(id)
                    )
                """)
                
                cursor.execute("""
                    SELECT id FROM chapter_self_checks 
                    WHERE novel_id = ? AND chapter_number = ?
                """, (novel_id, chapter_number))
                existing = cursor.fetchone()
                
                import uuid
                if existing:
                    cursor.execute("""
                        UPDATE chapter_self_checks
                        SET check_result = ?, overall_rating = ?, checked_at = ?
                        WHERE novel_id = ? AND chapter_number = ?
                    """, (
                        self_check.get('check_result', ''),
                        self_check.get('overall_rating', ''),
                        self_check.get('checked_at', ''),
                        novel_id,
                        chapter_number
                    ))
                else:
                    check_id = f"check_{novel_id}_ch{chapter_number}_{uuid.uuid4().hex[:8]}"
                    cursor.execute("""
                        INSERT INTO chapter_self_checks 
                        (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        check_id,
                        novel_id,
                        chapter_number,
                        self_check.get('check_result', ''),
                        self_check.get('overall_rating', ''),
                        self_check.get('checked_at', '')
                    ))
            
            logger.info(f"第{chapter_number}章自检结果已保存")
        
        except Exception as e:
            logger.warning(f"保存自检结果失败: {e}")

    def get_statistics(self) -> Dict:
        """获取生成统计"""
        estimated_cost = estimate_cost(self.total_tokens_used)
        
        return {
            "total_tokens_used": self.total_tokens_used,
            "estimated_cost": estimated_cost,
            "chapters_generated": len(self.quality_results),
            "average_quality": (
                sum(q.overall_score for q in self.quality_results.values()) / 
                len(self.quality_results) if self.quality_results else 0
            )
        }
    
    async def generate_volume_summary(
        self,
        novel_id: str,
        volume_number: int
    ) -> Optional[str]:
        """生成卷级摘要"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT * FROM volumes 
                    WHERE novel_id = ? AND volume_number = ?
                """, (novel_id, volume_number))
                volume = cursor.fetchone()
                
                if not volume:
                    return None
                
                cursor.execute("""
                    SELECT chapter_number, title, content 
                    FROM chapters 
                    WHERE novel_id = ? AND chapter_number >= ? AND chapter_number <= ?
                    ORDER BY chapter_number
                """, (novel_id, volume['start_chapter'], volume['end_chapter']))
                
                chapters = cursor.fetchall()
            
            if not chapters:
                return None
            
            chapter_summaries = []
            for ch in chapters:
                content_preview = ch['content'][:500] if ch['content'] else ''
                chapter_summaries.append(f"第{ch['chapter_number']}章《{ch['title']}》：{content_preview}...")

            # 纪实模式：卷级结构化设定（3字段非空才拼，网文卷为空字符串走原逻辑）
            vol_dict = dict(volume)
            core_pos = vol_dict.get('core_positioning', '') or ''
            story_types = vol_dict.get('story_types', '') or ''
            vol_theme = vol_dict.get('volume_theme', '') or ''
            structured_block = ""
            if core_pos or story_types or vol_theme:
                structured_block = "\n卷级结构化设定：\n"
                if core_pos:
                    structured_block += f"卷定位：{core_pos}\n"
                if story_types:
                    structured_block += f"案例类型：{story_types}\n"
                if vol_theme:
                    structured_block += f"卷主旨：{vol_theme}\n"

            llm_client = self.llm_router.get_client("context_hygiene")

            summary = await llm_client.async_generate_text(
                prompt=f"""请为以下卷的所有章节生成一份简洁的卷级摘要（不超过800字），概括主要剧情发展、角色变化和关键事件：

卷名：{volume['title']}{structured_block}
章节内容：
{chr(10).join(chapter_summaries)}

请生成摘要：""",
                max_tokens=1500,
                temperature=0.3,
                affinity_key=f"novel_{self.config.novel_id}"
            )
            
            if summary:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE volumes SET summary = ? WHERE novel_id = ? AND volume_number = ?
                    """, (summary, novel_id, volume_number))
            
            return summary
            
        except Exception as e:
            logger.error(f"生成卷级摘要失败: {e}")
            return None
