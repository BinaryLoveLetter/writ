"""Create a metadata-only Markdown trial report from a live drill JSON report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.self_use_trial_report_check import check_report_text, format_issues  # noqa: E402


FORBIDDEN_JSON_KEYS = {
    "api_key",
    "api_key_value",
    "auth_token",
    "auth_token_value",
    "chapter_content",
    "content",
    "evidence_text",
    "manuscript_content",
    "prompt",
    "prompt_text",
    "raw_prompt",
    "raw_response",
}

PRIVATE_PATH_RE = re.compile(r"\b(data|backups|exports|downloads)[/\\][^\s|]+", re.IGNORECASE)


def load_json_report(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"JSON 报告不存在：{path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("JSON 报告根节点必须是对象。")
    return data


def validate_json_report(data: dict[str, Any]) -> None:
    if data.get("content_included") is True:
        raise ValueError("JSON 报告标记 content_included=true，禁止生成入库报告。")
    forbidden_paths = list(_find_forbidden_paths(data))
    if forbidden_paths:
        raise ValueError("JSON 报告包含禁止字段：" + ", ".join(forbidden_paths[:8]))


def render_markdown_report(data: dict[str, Any]) -> str:
    validate_json_report(data)
    generated_date = _date_only(data.get("generated_at")) or datetime.now().date().isoformat()
    last_status = _dict(data.get("last_status"))
    exports = _dict(data.get("exports"))
    readiness = _dict(data.get("report_sections")).get("content_quality") or {}
    manual_actions = data.get("manual_actions")
    issue_rows = _issue_rows(data, manual_actions if isinstance(manual_actions, list) else [])
    export_formats = _join_list(data.get("export_formats"))
    export_chars = _export_chars(exports)
    llm_calls = "true" if data.get("llm_calls") is True else "false"

    return "\n".join(
        [
            "# 自用真实写作小样本验收报告",
            "",
            "本报告由 live JSON 统计字段生成，只保留 metadata-only 结果；请人工补齐供应商、模型、预算和运行前检查结论。",
            "",
            "## 基本信息",
            "",
            "| 字段 | 值 |",
            "| --- | --- |",
            f"| 验收日期 | {generated_date} |",
            "| 执行人 | 本机自用 |",
            "| 运行环境 | Windows / 本地 Web |",
            f"| 后端地址 | {_cell(data.get('root_url') or 'http://127.0.0.1:8000')} |",
            "| 前端地址 | http://127.0.0.1:3000 |",
            "| 数据目录 | 已按本地配置使用；不写私有绝对路径 |",
            "| API Key 配置方式 | 请从本机配置补填；不写真实值 |",
            "| Provider | 请补填供应商名称 |",
            "| 模型 | 请补填模型名 |",
            "| 成本预算 | 请补填预算上限 |",
            "",
            "## 运行前检查",
            "",
            "| 检查项 | 结果 | 备注 |",
            "| --- | --- | --- |",
            "| 已备份 `DB_DIR` 或默认数据目录 | 待人工确认 | 不写私有路径 |",
            "| `git status --short` 未显示密钥、数据库、导出正文 | 待人工确认 | |",
            "| 后端健康检查 HTTP 200 | 待人工确认 | |",
            "| 前端页面可访问 | 待人工确认 | |",
            "| API 配置页连接测试通过 | 待人工确认 | |",
            "| 预算和章节规模已确认 | 待人工确认 | |",
            "",
            "## 小样本配置",
            "",
            "| 字段 | 值 |",
            "| --- | --- |",
            f"| 测试小说 ID | {_cell(data.get('novel_id') or 'dry-run 未创建')} |",
            f"| 小说类型 | {_cell(data.get('profile') or 'small')} |",
            f"| 目标章节数 | {_cell(data.get('chapters'))} |",
            f"| 目标单章字数 | {_cell(data.get('chapter_length'))} |",
            "| 生成模式 | 顺序生成 |",
            "| 最大并发数 | 1 |",
            "| 上下文窗口 | 1 |",
            "| 质量检查 | 关闭 |",
            "| 自动重试 | 关闭 |",
            "",
            "## 执行结果",
            "",
            "| 字段 | 值 |",
            "| --- | --- |",
            f"| 实际生成章节数 | {_cell(_completed_chapters(last_status, data))} |",
            f"| 成功章节数 | {_cell(_completed_chapters(last_status, data))} |",
            f"| 失败章节数 | {_cell(last_status.get('failed_chapters', 0))} |",
            "| 暂停/继续次数 | 0 |",
            f"| 断点恢复次数 | {_cell(data.get('resume_count', 0))} |",
            f"| 任务是否正常完成 | {_yes_no(data.get('completed'))} |",
            f"| 任务中心是否能看到状态 | {_yes_no(bool(last_status))} |",
            f"| 断点列表是否能判断恢复位置 | {_checkpoint_state(data)} |",
            "| 章节自检是否完成 | 待人工确认 |",
            f"| 发布检查分数 | {_cell(data.get('readiness_score') or readiness.get('score') or '未运行')} |",
            f"| 发布检查阻断项数 | {_cell(_issue_count(readiness, 'blocker'))} |",
            f"| 发布检查警告数 | {_cell(_issue_count(readiness, 'warning'))} |",
            "| 是否生成低分修订草稿 | 待人工确认 |",
            "| 修订应用/回滚是否成功 | 待人工确认 |",
            f"| 导出格式 | {_cell(export_formats or '未导出')} |",
            "| 导出文件名 | 只写文件名，不写私有路径 |",
            f"| 导出字符数 | {_cell(export_chars)} |",
            f"| 真实 LLM 调用 | {llm_calls} |",
            "| 正文是否写入本报告 | false |",
            "",
            "## 观察结论",
            "",
            "只写现象和元数据，不写正文。",
            "",
            f"- 生成流程：{_flow_summary(data, last_status)}",
            f"- 断点恢复：恢复次数 {_cell(data.get('resume_count', 0))}。",
            f"- 任务中心：轮询次数 {_cell(data.get('status_poll_count', 0))}。",
            f"- 自检/修订：待人工补填 metadata-only 结论。",
            f"- 发布检查：{_readiness_summary(readiness)}",
            f"- 导出体验：{_export_summary(exports)}",
            "- 性能或等待时间：只记录耗时数字，不粘贴日志正文。",
            "",
            "## 问题清单",
            "",
            "| 编号 | 级别 | 页面/功能 | 复现步骤 | 实际现象 | 期望结果 | 是否阻塞继续自用 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            *issue_rows,
            "",
            "分级规则：",
            "",
            "- P0：阻塞自用主流程，例如无法启动、无法保存、生成结果丢失、密钥泄露风险。",
            "- P1：明显影响效率，例如恢复信息不清楚、错误提示不可操作、导出反馈缺失。",
            "- P2：体验优化，例如文案、布局、轻微视觉问题。",
            "",
            "## 后续处理",
            "",
            "| 项目 | 结论 |",
            "| --- | --- |",
            f"| 是否需要立即修复 P0 | {_yes_no(_has_blocker(data, readiness))} |",
            f"| 是否需要当前批次修复 P1 | {_yes_no(bool(issue_rows and '无' not in issue_rows[0]))} |",
            "| 是否可以扩大到 8-10 章 | 待人工确认 |",
            "| 是否需要先调整 API 配置或预算 | 待人工确认 |",
            "",
            "## 收工安全检查",
            "",
            "```powershell",
            "git status --short",
            "python scripts/self_use_readiness_check.py",
            "python scripts/self_use_trial_report_check.py SELF_USE_TRIAL_REPORT_TEMPLATE.md",
            "```",
            "",
            "检查结论：",
            "",
            "- 待人工确认未发现真实密钥。",
            "- 待人工确认未发现数据库、导出正文或包含正文的截图准备提交。",
            "- 报告保持 metadata-only。",
            "",
        ]
    )


def write_markdown_report(data: dict[str, Any], output: Path) -> None:
    rendered = render_markdown_report(data)
    issues = check_report_text(rendered)
    if issues:
        raise ValueError(format_issues(output, issues))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered + "\n", encoding="utf-8")


def _find_forbidden_paths(value: Any, prefix: str = "$") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            key_text = str(key)
            child_path = f"{prefix}.{key_text}"
            if key_text.lower() in FORBIDDEN_JSON_KEYS:
                findings.append(child_path)
            findings.extend(_find_forbidden_paths(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(_find_forbidden_paths(child, f"{prefix}[{index}]"))
    elif isinstance(value, str) and PRIVATE_PATH_RE.search(value):
        findings.append(prefix)
    return findings


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _cell(value: Any) -> str:
    if value is None or value == "":
        return "未记录"
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value).replace("|", "/").replace("\n", " ").strip()
    return text[:120] if text else "未记录"


def _date_only(value: Any) -> str:
    text = str(value or "")
    return text[:10] if re.match(r"\d{4}-\d{2}-\d{2}", text) else ""


def _join_list(value: Any) -> str:
    if not isinstance(value, list):
        return ""
    return ", ".join(_cell(item) for item in value)


def _completed_chapters(status: dict[str, Any], data: dict[str, Any]) -> Any:
    if "completed_chapters" in status:
        return status.get("completed_chapters")
    observations = data.get("chapter_observations")
    if isinstance(observations, list):
        return len([item for item in observations if _dict(item).get("outcome") == "completed"])
    return 0 if data.get("dry_run") else "未记录"


def _yes_no(value: Any) -> str:
    if value is True:
        return "是"
    if value is False:
        return "否"
    return "待人工确认"


def _checkpoint_state(data: dict[str, Any]) -> str:
    breakpoints = data.get("breakpoint_chapters")
    if isinstance(breakpoints, list) and breakpoints:
        return "是" if data.get("resume_count") else "待人工确认"
    return "未触发"


def _issue_count(readiness: dict[str, Any], severity: str) -> Any:
    counts = _dict(readiness.get("issue_counts"))
    return counts.get(severity, 0)


def _export_chars(exports: dict[str, Any]) -> str:
    values = []
    for format_name, payload in exports.items():
        payload_dict = _dict(payload)
        if "content_chars" in payload_dict:
            values.append(f"{format_name}: {payload_dict['content_chars']}")
        elif "total_words" in payload_dict:
            values.append(f"{format_name}: words {payload_dict['total_words']}")
    return "; ".join(values) if values else "未记录"


def _flow_summary(data: dict[str, Any], status: dict[str, Any]) -> str:
    if data.get("dry_run"):
        return "dry-run 已生成计划，不调用真实 LLM。"
    return f"任务状态 {_cell(status.get('status') or ('completed' if data.get('completed') else '未记录'))}。"


def _readiness_summary(readiness: dict[str, Any]) -> str:
    if not readiness:
        return "未运行或 JSON 未记录。"
    return (
        f"状态 {_cell(readiness.get('status'))}，"
        f"blocker {_cell(_issue_count(readiness, 'blocker'))}，"
        f"warning {_cell(_issue_count(readiness, 'warning'))}。"
    )


def _export_summary(exports: dict[str, Any]) -> str:
    if not exports:
        return "未导出或 JSON 未记录。"
    return "已记录导出格式和字符/字数统计，不记录导出正文。"


def _issue_rows(data: dict[str, Any], manual_actions: list[Any]) -> list[str]:
    rows: list[str] = []
    if data.get("error_type"):
        rows.append(
            f"| 1 | P0 | 真实验收脚本 | 查看 JSON error_type | {_cell(data.get('error_type'))} | 真实验收可完成 | 是 |"
        )
    for action in manual_actions[:5]:
        action_dict = _dict(action)
        severity = "P1" if action_dict.get("severity") == "warning" else "P0"
        rows.append(
            f"| {len(rows) + 1} | {severity} | {_cell(action_dict.get('code'))} | 复核 metadata | {_cell(action_dict.get('reason') or action_dict.get('code'))} | 给出可执行处理结论 | 待判断 |"
        )
    if not rows:
        rows.append("| 1 | 无 | 无 | 无 | 未发现需记录问题 | 继续按小样本结论推进 | 否 |")
    return rows


def _has_blocker(data: dict[str, Any], readiness: dict[str, Any]) -> bool:
    return bool(data.get("error_type") or _issue_count(readiness, "blocker"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert live JSON report to metadata-only Markdown.")
    parser.add_argument("json_report", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    data = load_json_report(args.json_report)
    write_markdown_report(data, args.output)
    print(f"Report written: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
