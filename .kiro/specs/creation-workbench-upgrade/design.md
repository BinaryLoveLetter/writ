# 设计文档：创作工作台可信化改造

## 1. 设计结论

四个改造方向应围绕三个共享对象构建：

```text
Artifact：稿件版本包
QualityReport：质量报告
RevisionBatch：修订批次
```

创作向导只消费状态和下一步动作。质量检查只对指定 Artifact 产生报告。批量修订只生成新的 Artifact，并通过现有保存事务应用。

## 2. 现有代码复用

| 现有能力 | 复用位置 | 改造方式 |
|---|---|---|
| 产品下一步动作 | `ProductWorkspace.vue`、`NextBestActionPanel.vue`、 `GET /novels/{id}/next-actions` | 扩展为创建向导 |
| 生成阶段 | `web/api/services/chapter_engine.py`、 `chapter_lifecycle_tracker.py` | 插入 Artifact 创建点 |
| 计划/结果契约 | `chapter_result_contract.py`、 `chapter_result_contracts` | 关联 Artifact |
| 安全保存 | `chapter_write_service.py`、 `chapter_edit_store.py` | 同事务写入 Manuscript Artifact |
| 质量检查 | `chapter_quality_metrics.py`、 `chapter_rule_audit.py`、 `story_scale_quality_audit.py`、 `manuscript_integrity_audit.py` | 聚合为统一报告 |
| 批量修订 | `web/api/services/check/`、 `chapter_revision_batches`、 `chapter_revision_batch_items` | 增加预览、Diff 和撤销 |
| 迁移 | `web/database.py` | 新增 v28-v31 |
| 前端测试 | `web/frontend/src/tests/` | 新增向导、证据链、Diff 测试 |

## 3. 目标架构

```mermaid
flowchart TD
    UI[Vue 创作工作台] --> API[FastAPI]
    API --> WF[创作向导服务]
    API --> GEN[章节生成流水线]
    API --> QA[质量聚合服务]
    API --> REV[批量修订服务]

    GEN --> ART[chapter_artifacts]
    QA --> QR[chapter_quality_reports]
    QA --> QD[chapter_quality_dimensions]
    REV --> SNAP[chapter_revision_snapshots]
    REV --> BATCH[chapter_revision_batches]

    ART --> REL[artifact_relations]
    SNAP --> ART
    QR --> ART
    BATCH --> SNAP
    API --> DB[(SQLite v28-v31)]
```

## 4. 数据模型

### 4.1 novel_workflow_state

```text
id TEXT PRIMARY KEY
novel_id TEXT NOT NULL
step_key TEXT NOT NULL
status TEXT NOT NULL
completed_at TEXT
skipped_at TEXT
metadata_json TEXT DEFAULT '{}'
updated_at TEXT DEFAULT CURRENT_TIMESTAMP
UNIQUE(novel_id, step_key)
```

状态：`pending`、`active`、`complete`、`skipped`、`blocked`。

### 4.2 chapter_artifacts

```text
id TEXT PRIMARY KEY
novel_id TEXT NOT NULL
chapter_id TEXT
chapter_number INTEGER NOT NULL
artifact_type TEXT NOT NULL
content TEXT NOT NULL
content_sha256 TEXT NOT NULL
parent_artifact_id TEXT
source_refs_json TEXT DEFAULT '{}'
prompt_version TEXT DEFAULT ''
provider TEXT DEFAULT ''
model TEXT DEFAULT ''
created_by TEXT DEFAULT 'system'
status TEXT NOT NULL
created_at TEXT DEFAULT CURRENT_TIMESTAMP
```

类型：`plan`、`candidate`、`reviewed_candidate`、`revision_candidate`、`manuscript`、`archived`。

### 4.3 artifact_relations

```text
id TEXT PRIMARY KEY
source_artifact_id TEXT NOT NULL
target_artifact_id TEXT NOT NULL
relation_type TEXT NOT NULL
created_at TEXT DEFAULT CURRENT_TIMESTAMP
UNIQUE(source_artifact_id, target_artifact_id, relation_type)
```

### 4.4 chapter_quality_reports

```text
id TEXT PRIMARY KEY
novel_id TEXT NOT NULL
chapter_id TEXT
chapter_number INTEGER NOT NULL
artifact_id TEXT NOT NULL
overall_score REAL
passed INTEGER DEFAULT 0
blocker_count INTEGER DEFAULT 0
warning_count INTEGER DEFAULT 0
report_json TEXT DEFAULT '{}'
created_at TEXT DEFAULT CURRENT_TIMESTAMP
```

### 4.5 chapter_quality_dimensions

```text
id TEXT PRIMARY KEY
report_id TEXT NOT NULL
dimension_key TEXT NOT NULL
score REAL
status TEXT NOT NULL
issue_count INTEGER DEFAULT 0
summary TEXT DEFAULT ''
UNIQUE(report_id, dimension_key)
```

### 4.6 修订表扩展

`chapter_revision_batches` 新增：

```text
mode TEXT DEFAULT 'low_score'
start_chapter INTEGER
end_chapter INTEGER
preview_only INTEGER DEFAULT 0
apply_policy TEXT DEFAULT 'manual'
diff_status TEXT DEFAULT 'pending'
undo_status TEXT DEFAULT 'not_requested'
source_artifact_id TEXT
```

`chapter_revision_batch_items` 新增：

```text
before_artifact_id TEXT
after_artifact_id TEXT
diff_status TEXT DEFAULT 'pending'
diff_summary_json TEXT DEFAULT '{}'
apply_status TEXT DEFAULT 'pending'
rollback_status TEXT DEFAULT 'not_requested'
```

`chapter_revision_snapshots` 新增：

```text
batch_id TEXT
before_artifact_id TEXT
after_artifact_id TEXT
diff_summary_json TEXT DEFAULT '{}'
undo_group_id TEXT
```

## 5. 关键流程

### 5.1 生成一条章节

```mermaid
sequenceDiagram
    participant U as 用户
    participant G as 生成流水线
    participant A as ArtifactStore
    participant Q as 质量服务
    participant S as 安全保存

    U->>G: 开始生成
    G->>A: 创建 plan
    G->>A: 创建 candidate
    G->>Q: 绑定 candidate 做审查
    Q-->>G: 维度报告和硬阻断
    G->>A: 创建 reviewed_candidate
    G->>S: 保存 reviewed_candidate
    S->>A: 同事务创建 manuscript
    S-->>U: 保存成功和证据链摘要
```

### 5.2 批量修订

```text
创建批次
→ 校验章节范围
→ 生成 Revision Candidate
→ 计算 Diff
→ 用户逐章或批量确认
→ save_chapter_content_async
→ 创建修订快照
→ 用户单章/整批撤销
```

## 6. API 设计

### 6.1 创作向导

```text
GET   /api/novels/{novel_id}/workflow
PATCH /api/novels/{novel_id}/workflow/{step_key}
GET   /api/novels/{novel_id}/next-actions
```

`next-actions` 增加：

```json
{
  "primary_action": {},
  "workflow_steps": [],
  "blocked_reason": null
}
```

### 6.2 证据链

```text
GET /api/chapters/{chapter_id}/evidence-chain
GET /api/chapters/{chapter_id}/artifacts
GET /api/chapters/{chapter_id}/artifacts/{artifact_id}
```

只返回版本元数据、摘要、关系和报告状态。默认不返回完整 Prompt、Provider Payload 或密钥。

### 6.3 质量报告

```text
GET  /api/chapters/{chapter_id}/quality-report
POST /api/chapters/{chapter_id}/quality-check
```

`POST` 需要显式 `confirm_llm=true` 才允许调用模型。

### 6.4 修订批次

```text
POST /api/chapters/revision-batches/preview
GET  /api/chapters/revision-batches/{batch_id}
GET  /api/chapters/revision-batches/{batch_id}/diff
POST /api/chapters/revision-batches/{batch_id}/apply
POST /api/chapters/revision-batches/{batch_id}/rollback
POST /api/chapters/revision-batches/{batch_id}/items/{item_id}/rollback
```

应用、撤销和批量取消继续要求显式确认参数。

## 7. 前端设计

### 新组件

```text
web/frontend/src/components/creation-journey/
  CreationJourneyPanel.vue
  CreationJourneyStep.vue
  CreationJourneyPrimaryAction.vue

web/frontend/src/components/evidence-chain/
  EvidenceChainDrawer.vue
  EvidenceChainTimeline.vue
  ArtifactHashBadge.vue

web/frontend/src/components/quality/
  QualityDimensionGrid.vue
  QualityIssueList.vue
  QualityRevisionAction.vue

web/frontend/src/components/revision/
  RevisionBatchBuilder.vue
  RevisionDiffViewer.vue
  RevisionHistoryDrawer.vue
```

### 页面接入

- `ProductWorkspace.vue`：显示创作进度和主操作。
- `NovelDetail.vue`：显示小说级向导。
- `Editor.vue`：显示版本证据和质量维度。
- `BatchGeneration.vue`：显示批次范围、预览和 Diff。
- `TaskCenter`：显示批次应用、撤销和失败状态。

## 8. 错误处理

- Artifact 创建失败：生成结果保留为内存候选，但不得标记保存。
- 审核失败：候选稿标记 `review_failed`，可重试，不写正文。
- 保存失败：事务回滚，保留候选稿和错误事件。
- 版本冲突：返回 409，包含当前版本标记。
- Diff 计算失败：批次停留在 `preview_ready`，不允许应用。
- 撤销冲突：返回当前正文版本，不覆盖后续编辑。
- 数据库迁移失败：保持旧结构，不写半迁移数据。

## 9. 安全要求

- Artifact 和质量报告只保存必要的模型标识，不保存密钥。
- 错误摘要继续复用敏感信息脱敏。
- 用户正文属于敏感数据，所有证据链接口只读并受现有鉴权保护。
- 任何批量写入都必须限定 `novel_id`、`chapter_id` 或 `batch_id`，不允许无范围更新。
- 历史数据没有证据链时显示未知，不得补造。

## 10. 测试策略

### 后端

- v27 到 v31 迁移测试。
- Artifact SHA-256、父子关系和状态转换测试。
- 审核稿与保存稿不一致测试。
- 质量维度聚合和 `unknown` 测试。
- 批量修订预览、应用、部分失败、单章撤销和整批撤销测试。
- 版本冲突和重复应用测试。
- 敏感信息脱敏测试。

### 前端

- 向导步骤计算和模式切换测试。
- 证据链时间线和异常状态测试。
- 质量维度展开和问题跳转测试。
- Diff、章节范围、逐章确认测试。
- 单章和整批撤销状态测试。

### 端到端

```text
创建小说
→ 完成向导
→ 生成候选稿
→ 质量审核
→ 保存
→ 查看证据链
→ 创建 3 章修订
→ 查看 Diff
→ 应用
→ 单章撤销
→ 整批撤销
```

## 11. 发布策略

1. 为四个能力分别增加 feature flag。
2. M188 先双写 Artifact，但不改变旧保存结果。
3. M189 先生成影子质量报告，旧总分继续生效。
4. M190 默认 `preview_only=true`，不允许自动覆盖。
5. 迁移通过、测试通过后逐步开放。
6. 证据链不回填历史生成记录，只对新生成和新修订生效。