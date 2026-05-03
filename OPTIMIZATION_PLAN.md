# 天章云锦 — 竞品对标优化计划

> 基于 InkOS / webnovel-writer / Novel-OS / novel-master 等竞品对比分析，制定分阶段优化路线

---

## Phase 1：反检测与过审能力（P0 — 决定能否上线起点）

### 1.1 对接 GPTZero / 反AIGC 检测 API

**现状**：Anti-Slop v2 只做内部词级检测，无外部AI检测能力
**竞品**：InkOS 已内置 GPTZero API + 反检测改写管线
**目标**：生成内容通过主流 AI 检测工具

**任务清单**：
- [ ] 新增 `web/api/services/ai_detector.py`：统一封装 GPTZero / Originality.ai / ZeroGPT API
- [ ] 在 `_check_quality` 中增加外部AI检测步骤（可选开关）
- [ ] 检测未通过时触发 `_anti_detection_rewrite` 改写管线
- [ ] 改写策略：句式重组→同义替换→口语化注入→人类写作习惯模拟
- [ ] 在前端设置页增加「反检测」开关和阈值配置
- [ ] API 路由：`POST /api/novels/{id}/detect-ai/{chapter_number}`

**预估改动**：
| 文件 | 改动 |
|------|------|
| 新增 `web/api/services/ai_detector.py` | ~300行 |
| 修改 `chapter_engine.py` | _check_quality 中增加检测步骤 |
| 新增 `web/api/routes/detection.py` | API路由 |
| 修改 `web/main.py` | 注册路由 |

### 1.2 反检测改写管线

**策略**（参考 InkOS spot-fix + 人类写作习惯研究）：

```
原文 → 句式变体 → 口语化注入 → 不完美模拟 → 人类习惯注入 → 再检测
```

| 改写层 | 具体操作 | 示例 |
|--------|---------|------|
| 句式变体 | 主被动转换、长句拆短、短句合并 | "他感到了恐惧" → "恐惧攥住了他" |
| 口语化注入 | 随机插入语气词、省略主语 | "他走过去打开了门" → "走过去，把门推开了" |
| 不完美模拟 | 模拟人类写作的"不完美"：重复用词、轻微跑题 | 在关键段落插入1-2句看似多余实则合理的描写 |
| 人类习惯 | 模拟人类写作节奏：段落长度不均、对话中偶尔省略标签 | 短段落1-2句，长段落5-8句，交替出现 |

---

## Phase 2：Agent 架构升级（P1 — 决定生成质量上限）

### 2.1 从 3 Agent 扩展到 8 Agent

**现状**：CriticAgent → EditorAgent → VerifierAgent（3个，仅用于修订）
**竞品**：InkOS 10个专业Agent（Radar/Planner/Composer/Architect/Writer/Observer/Reflector/Normalizer/Auditor/Reviser）
**目标**：覆盖创作全流程的专业Agent团队

**新 Agent 架构**：

```
                    ┌─────────────┐
                    │  Orchestrator│ ← 总调度（现有逻辑升级）
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
     ┌─────┴─────┐   ┌─────┴─────┐   ┌─────┴─────┐
     │  Planning  │   │  Writing  │   │  Quality   │
     │   Group    │   │   Group   │   │   Group    │
     └─────┬─────┘   └─────┬─────┘   └─────┬─────┘
           │               │               │
    ┌──────┴──────┐  ┌─────┴─────┐  ┌──────┴──────┐
    │             │  │           │  │             │
 Planner      Radar  Writer   Normalizer  Auditor   Reviser
 (大纲规划)  (市场雷达) (写手)  (字数/节奏)  (审计官)  (修订者)
```

**任务清单**：
- [ ] 新增 `web/api/services/agents/planner_agent.py`：章节意图生成+必含/排除元素
- [ ] 新增 `web/api/services/agents/radar_agent.py`：市场趋势+读者偏好分析
- [ ] 新增 `web/api/services/agents/observer_agent.py`：从生成内容中提取事实更新状态
- [ ] 新增 `web/api/services/agents/normalizer_agent.py`：字数/节奏/段落长度调整
- [ ] 重构现有 CriticAgent → AuditorAgent（对齐InkOS命名）
- [ ] 重构现有 EditorAgent → ReviserAgent
- [ ] 重构现有 VerifierAgent → 合并入 AuditorAgent
- [ ] 在 `chapter_engine.py` 中串联新 Agent 流程

**Agent 职责对比**：

| Agent | 职责 | 触发时机 | 模型建议 |
|-------|------|---------|---------|
| Planner | 生成章节意图、必含/排除元素列表 | 每章生成前 | 高质量模型 |
| Radar | 分析市场趋势、读者偏好 | 创建小说时/按需 | 便宜模型 |
| Writer | 根据大纲+世界状态生成正文 | 核心生成 | 最高质量模型 |
| Observer | 从正文提取事实、更新状态 | 生成后 | 便宜模型 |
| Normalizer | 调整字数/节奏/段落长度 | 生成后 | 便宜模型 |
| Auditor | 多维连续性审计 | 生成后 | 中等模型 |
| Reviser | 修复审计发现的问题 | 审计不通过时 | 高质量模型 |

### 2.2 Radar Agent（市场雷达）

**竞品参考**：InkOS 的 Radar Agent
**目标**：让系统知道"什么好卖"

**任务清单**：
- [ ] 新增 `web/api/services/market_radar.py`
- [ ] 起点/番茄热门榜单爬取（合规API或手动导入）
- [ ] 题材热度趋势分析
- [ ] 读者偏好关键词提取
- [ ] 生成"市场洞察报告"注入小说创建流程
- [ ] API路由：`GET /api/market/trends`、`POST /api/market/analyze`

---

## Phase 3：记忆系统增强（P1 — 决定长篇一致性）

### 3.1 记忆系统并行化验证

**现状**：post_chapter_update 已改为并行，但缺乏写入冲突保护
**目标**：确保12个记忆模块并行更新时不冲突

**任务清单**：
- [ ] 为每个记忆模块的数据库写入添加乐观锁（chapter_number版本号）
- [ ] 冲突时自动重试（最多3次）
- [ ] 添加记忆系统健康检查API：`GET /api/novels/{id}/memory-health`

### 3.2 记忆快照与回滚

**竞品参考**：webnovel-writer 的 state.json + memory_scratchpad
**目标**：支持记忆状态回滚，避免错误传播

**任务清单**：
- [ ] 新增 `web/api/services/memory_snapshot.py`
- [ ] 每章生成后自动创建记忆快照（SQLite备份）
- [ ] 支持回滚到任意章节的记忆状态
- [ ] API路由：`POST /api/novels/{id}/memory-snapshot`、`POST /api/novels/{id}/memory-rollback/{chapter}`

---

## Phase 4：题材与风格扩展（P2 — 决定覆盖面）

### 4.1 题材模板从 10 种扩展到 30+

**竞品参考**：webnovel-writer 37种题材模板
**目标**：覆盖起点/番茄主流题材

**新增题材清单**：

| 批次 | 题材 | 优先级 |
|------|------|--------|
| 第1批 | 历史/末世/系统流（已有框架补全） | 高 |
| 第2批 | 无限流/诸天流/快穿/重生/赘婿 | 高 |
| 第3批 | 机甲/赛博/克苏鲁/灵异/盗墓 | 中 |
| 第4批 | 种田/美食/直播/娱乐圈/体育 | 中 |
| 第5批 | 宫斗/宅斗/种马/后宫/百合 | 低 |
| 第6批 | 二次元/轻小说/同人多维度 | 低 |

**任务清单**：
- [ ] 每个题材包含：节奏模板 + 爽点类型 + 禁忌词 + 陈词列表 + 开篇模板 + 词汇表
- [ ] 在 `genre_profiles.py` 中按批次添加
- [ ] 前端题材选择器支持搜索和分类

### 4.2 参考作品深度学习

**竞品参考**：InkOS 的 style_profile.json
**目标**：从参考库（剑来等）中提取更深层的写作模式

**任务清单**：
- [ ] 增强 `_do_deep_analyze` 分析维度：段落节奏分布、对话/描写比例、情绪曲线、转折密度
- [ ] 新增"段落级风格指纹"：统计真实作品的段落长度分布、对话标签多样性、感官描写密度
- [ ] 将风格指纹注入生成Prompt，替代当前的简单style_notes
- [ ] 支持多参考风格混合（加权平均）

---

## Phase 5：自动化与运维（P2 — 决定可用性）

### 5.1 Daemon 守护模式

**竞品参考**：InkOS 的 daemon 模式
**目标**：后台自动写作，无需人工干预

**任务清单**：
- [ ] 新增 `web/api/services/writing_daemon.py`
- [ ] 支持定时写作（如每天生成2章）
- [ ] 支持连续写作（上一章完成自动开始下一章）
- [ ] 异常自动恢复（API超时/模型错误自动重试）
- [ ] 进度通知（WebSocket推送/Webhook通知）
- [ ] API路由：`POST /api/daemon/start`、`POST /api/daemon/stop`、`GET /api/daemon/status`

### 5.2 批量操作与进度管理

**任务清单**：
- [ ] 支持批量生成大纲（一次性规划整卷）
- [ ] 支持批量质量检查（一次检查多章）
- [ ] 支持批量导出（整卷/整书导出ePub）
- [ ] 写作进度看板（前端Dashboard增强）

---

## 实施优先级与时间线

```
Week 1-2: Phase 1（反检测） ← 决定能否上线
    ├── 1.1 GPTZero API对接
    └── 1.2 反检测改写管线

Week 3-4: Phase 2（Agent升级）
    ├── 2.1 8 Agent架构
    └── 2.2 Radar Agent

Week 5: Phase 3（记忆增强）
    ├── 3.1 并行写入保护
    └── 3.2 快照与回滚

Week 6-7: Phase 4（题材扩展）
    ├── 4.1 30+题材模板
    └── 4.2 参考深度学习

Week 8: Phase 5（自动化）
    ├── 5.1 Daemon守护
    └── 5.2 批量操作
```

---

## 预期收益

| Phase | 完成后效果 | 起点过审概率 |
|-------|-----------|-------------|
| Phase 1 | AI检测通过率从 ~30% 提升到 ~80% | 60% |
| Phase 2 | 生成质量从55分提升到70分 | 75% |
| Phase 3 | 50章+长篇一致性保障 | 80% |
| Phase 4 | 覆盖主流题材，风格更多样 | 85% |
| Phase 5 | 全自动写作，人工仅需审核 | 90% |

**全部完成后，系统输出可稳定达到起点签约线（70分），AI检测通过率80%+，具备商业化运营能力。**
