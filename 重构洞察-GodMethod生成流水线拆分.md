# 重构洞察：`generate_single_chapter` God Method — 将递归重试流水线拆分为可测试的 Phase Pipeline

## 问题定位

**文件**: [chapter_engine.py](file:///d:/AI/github氛围编程/writ/web/api/services/chapter_engine.py)
**类/方法**: `ChapterGenerationEngine.generate_single_chapter`  
**行号**: [L110-L408](file:///d:/AI/github氛围编程/writ/web/api/services/chapter_engine.py#L110-L408)  
**严重程度**: 高（可维护性风险）

---

## 问题描述

`generate_single_chapter` 方法体约 **300 行**，集中承载了章节生成的整个生命周期——从令牌限流、上下文构建、AI 调用、质量检查、自动修订、Normalizer 处理、风格润色，到保存结果和记忆系统更新，共 **6+ 个独立阶段**。与此同时，重试逻辑通过**递归自调用**实现，`_cleanup_task` 的资源清理逻辑被**散落在 3 处不同的代码路径**中——中间 retry 点（L262、L299）、异常 handler 内（L400）、以及 finally 块（L407）。

这是一个教科书级的 **God Method 反模式**。

### 核心症状

1. **单方法承载 6+ 个生命周期阶段**，而 docstring 自身已明确列出这些阶段：
   - `created` → `context_fork` → `generating` → `quality_check` → `saving` → `completed/failed`
   - 但实际上还嵌入了 PlannerAgent、NormalizerAgent、风格润色、记忆更新等额外逻辑
2. **重试控制流用递归实现**，存在 3 条互不相识的递归路径：
   - L262-267: 规则审查 critical 问题 → 递归重试
   - L299-302: 质量评分低于阈值 → 递归重试
   - L397-403: 顶层异常 → 递归重试
3. **`_cleanup_task` 调用散落在代码各处**，且递归+finally 导致同一逻辑 task 可能被清理多次
4. **阶段之间强耦合**：Phase 4.5 NormalizerAgent 排在 Phase 5 saving **之后**执行（L310 声明 saving，L312 才开始 Normalizer），annotation 与代码实际顺序不一致
5. **每个阶段无法独立测试**——必须 mock 整个 300 行的上下文才能测试任一阶段

### 代码结构示意

```
async def generate_single_chapter(self, ...):
    task_id = self._make_task_id(...)
    self._register_task(task_id, ...)
    try:
        # Phase 1: 限流
        # Phase 2: 上下文分叉 + 清洁
        # Phase 2.5: PlannerAgent
        # Phase 2.6: 桥段复读检测
        # Phase 3: AI生成
        # Phase 3.1: 字数补全
        # Phase 3.5: 规则审查 → [递归重试点 1]
        # Phase 4: 质量检查 → Agent修订 → [递归重试点 2]
        # Phase 5: NormalizerAgent（标注为saving之后）
        # Phase 4.6: 风格润色
        # Phase 5: 保存
        # Phase 6: 记忆更新 + 统计
        return result
    except Exception:
        → [递归重试点 3]
    finally:
        self._cleanup_task(task_id)
```

---

## 重构目标

将 `generate_single_chapter` 从一个庞大的递归方法**拆分为显式的 Phase Pipeline**，每个 phase 是独立的方法或 handler 对象，通过一个主循环驱动，阶段顺序可配置、可插拔、可独立测试。

### 具体收益

| 维度 | 当前 | 重构后 |
|------|------|--------|
| 方法长度 | ~300行 | 主循环 ~30行，每 phase ~20-50行 |
| 重试机制 | 3处递归自调用 | 循环 + 显式状态机 |
| 资源清理 | 散落3处 | 集中在一处 finally |
| 可测试性 | 无法单独测试任一 phase | 每 phase 可 mock 独立测试 |
| 阶段扩展 | 需在方法体内插入代码 | 注册新 handler 即可 |
| Phase 顺序 | 硬编码且与注释不一致 | Pipeline 配置驱动，显式声明 |

---

## 建议重构方案

### 核心思路：Pipeline + 循环重试

```python
# 定义每个 phase 的接口
class PhaseResult:
    success: bool
    data: dict
    retry: bool            # 是否触发重试
    retry_feedback: str    # 重试时的反馈信息

# 主循环替代递归
async def generate_single_chapter(self, chapter_number, novel_id):
    task_id = self._register_and_get_task_id(chapter_number, novel_id)
    retry_count = 0
    quality_feedback = ""
    
    try:
        while retry_count <= self.config.max_retries:
            # Phase 1: 上下文准备
            context = await self._phase_prepare_context(novel_id, chapter_number)
            
            # Phase 2: AI 生成
            chapter_data = await self._phase_generate(context, chapter_number, quality_feedback)
            
            # Phase 3: 后处理（Normalizer、润色等）
            chapter_data = await self._phase_postprocess(chapter_data, context)
            
            # Phase 4: 质量检查 + 判定是否重试
            check = await self._phase_quality_check(chapter_data, context, chapter_number)
            if check.needs_retry and retry_count < self.config.max_retries:
                quality_feedback = check.retry_feedback
                retry_count += 1
                continue
            
            # Phase 5: 保存
            await self._phase_save(chapter_data, novel_id, chapter_number)
            return self._build_result(chapter_data, chapter_number)
        
        return None
    finally:
        self._cleanup_task(task_id)
```

### 拆分后的 Phase 方法

| Phase 方法 | 职责 | 原行号 |
|-----------|------|--------|
| `_phase_prepare_context` | 限流、上下文获取、Hygiene Pipeline、PlannerAgent、复读检测 | L142-L220 |
| `_phase_generate` | AI API 调用 + 字数自适应补全 | L222-L249 |
| `_phase_rule_audit` | 章末规则审查（可融入质量检查） | L251-L269 |
| `_phase_postprocess` | NormalizerAgent + 风格润色 | L312-L356 |
| `_phase_quality_check` | 质量评分 + Agent 协作修订 + 自检 + 重试判定 | L271-L307 |
| `_phase_save` | 持久化章节 + 自检结果 + 记忆更新 | L358-L372 |

### 关键改进点

1. **递归 → 循环**：重试逻辑集中在一处 `while` 循环，不再有 3 处递归 return
2. **资源清理集中化**：`_cleanup_task` 只在 finally 中调用一次
3. **Phase 顺序显式化**：注释与代码顺序一致，不再出现 "Phase 5" 后才是 "Phase 4.5" 的情况
4. **可测试性**：每个 `_phase_*` 方法可独立 mock 和断言

---

## 风险与注意事项

- **重构范围较大**：涉及核心生成链路，需要充足的回归测试覆盖
- **行为保持一致性**：重构过程中需确保重试次数阈值、反馈信息格式等与现有行为完全一致
- **建议分批进行**：先将质量检查的重试逻辑提取为独立方法，再逐步拆分其他 phase
- **现有测试**：[test_generation_resume.py](file:///d:/AI/github氛围编程/writ/tests/test_generation_resume.py) 和 [test_chapter_quality_thresholds.py](file:///d:/AI/github氛围编程/writ/tests/test_chapter_quality_thresholds.py) 可作为回归测试的基线

---

## 预期收益

- **可维护性**：新增/调整生成流程中的任一环节，不再需要在 300 行方法中寻找插入点
- **可测试性**：每个 phase 可独立单元测试，不用构造完整生成上下文
- **可调试性**：Phase 之间的数据传递更清晰，问题定位更快
- **可扩展性**：未来增加新 phase（如情感弧线校验、角色弧完整性检查）只需注册新 handler