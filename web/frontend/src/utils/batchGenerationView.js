export const SCALE_PRESETS = [
  { value: "short_story", label: "20万短故事", detail: "67章·3卷" },
  { value: "novella", label: "50万中篇", detail: "125章·5卷" },
  { value: "novel", label: "80万长篇", detail: "200章·6卷" },
  { value: "long_novel", label: "100万超长篇", detail: "250章·8卷" },
  { value: "epic", label: "200万史诗", detail: "500章·10卷" },
  { value: "observation_210", label: "观察录210篇", detail: "210篇·7卷" },
];

export const PRESET_CONFIGS = {
  short_story: { total_chapters: 67, chapter_length: 3000 },
  novella: { total_chapters: 125, chapter_length: 4000 },
  novel: { total_chapters: 200, chapter_length: 4000 },
  long_novel: { total_chapters: 250, chapter_length: 4000 },
  epic: { total_chapters: 500, chapter_length: 4000 },
  observation_210: { total_chapters: 210, chapter_length: 3000 },
};

export const STATUS_LABELS = {
  pending: "待执行",
  running: "运行中",
  paused: "已暂停",
  cancelling: "取消中",
  cancelled: "已取消",
  completed: "已完成",
  completed_with_issues: "已完成(有问题)",
  failed: "已失败",
};

export const ITEM_STATUS_LABELS = {
  pending: "等待",
  running: "生成中",
  paused: "已暂停",
  completed: "已完成",
  completed_with_issues: "部分完成",
  failed: "失败",
  cancelled: "已取消",
};

export const TERMINAL_BATCH_STATUSES = [
  "cancelled",
  "completed",
  "completed_with_issues",
  "failed",
];

export const BATCH_LIMITS = {
  max_items: 5,
  max_total_chapters: 500,
  max_estimated_tokens: 3600000,
  large_chapter_threshold: 20,
  large_token_threshold: 60000,
};

function toSafeInt(value, fallback, min = 0, max = Number.MAX_SAFE_INTEGER) {
  const parsed = Number.parseInt(value, 10);
  if (!Number.isFinite(parsed)) return fallback;
  return Math.min(max, Math.max(min, parsed));
}

export function buildCostEstimate(items = []) {
  let totalChapters = 0;
  let estimatedWords = 0;

  items.forEach((item) => {
    const chapters = toSafeInt(item?.total_chapters, 10, 1, 500);
    const chapterLength = toSafeInt(item?.chapter_length, 3000, 500, 8000);
    totalChapters += chapters;
    estimatedWords += chapters * chapterLength;
  });

  const estimatedTokens = Math.round(estimatedWords * 1.8);
  const estimatedWritingCalls = totalChapters;
  const estimatedMonitoringCalls = items.length;
  const warnings = [];
  const hardViolations = [];

  if (items.length > BATCH_LIMITS.max_items) {
    hardViolations.push(
      `作品数 ${items.length} 超过上限 ${BATCH_LIMITS.max_items}`,
    );
  }
  if (totalChapters > BATCH_LIMITS.max_total_chapters) {
    hardViolations.push(
      `预计章节数 ${totalChapters} 超过上限 ${BATCH_LIMITS.max_total_chapters}`,
    );
  }
  if (estimatedTokens > BATCH_LIMITS.max_estimated_tokens) {
    hardViolations.push(
      `估算 token ${estimatedTokens} 超过上限 ${BATCH_LIMITS.max_estimated_tokens}`,
    );
  }

  const largeReasons = [];
  if (totalChapters > BATCH_LIMITS.large_chapter_threshold) {
    largeReasons.push(`预计章节数超过 ${BATCH_LIMITS.large_chapter_threshold}`);
  }
  if (estimatedTokens > BATCH_LIMITS.large_token_threshold) {
    largeReasons.push(`估算 token 超过 ${BATCH_LIMITS.large_token_threshold}`);
  }
  if (largeReasons.length > 0) {
    warnings.push(
      `批次规模较大，创建前需要显式确认: ${largeReasons.join("；")}`,
    );
  }
  warnings.push(...hardViolations);

  return {
    item_count: items.length,
    total_chapters: totalChapters,
    estimated_words: estimatedWords,
    estimated_tokens: estimatedTokens,
    estimated_writing_calls: estimatedWritingCalls,
    estimated_monitoring_calls: estimatedMonitoringCalls,
    estimated_total_calls: estimatedWritingCalls + estimatedMonitoringCalls,
    requires_confirmation: largeReasons.length > 0,
    limit_exceeded: hardViolations.length > 0,
    warnings,
    limits: { ...BATCH_LIMITS },
  };
}

export function batchResponseData(responseData, fallback = null) {
  return responseData?.data || fallback;
}

export function batchListResponseData(responseData, fallback = []) {
  return batchResponseData(responseData, fallback);
}

export function batchListParams(options = {}) {
  const params = {};
  if (options.status) params.status = options.status;
  if (options.limit) params.limit = options.limit;
  return params;
}

export function batchEstimatePayload(items = []) {
  return {
    name: "",
    concurrency: 1,
    items,
  };
}

export function batchCreatePayload(name, items = [], options = {}) {
  return {
    name,
    concurrency: 1,
    items,
    confirm_large_batch: Boolean(options.confirmLargeBatch),
  };
}

export function batchEventsParams(limit = 50) {
  return { limit };
}

export function batchExportSummaryParams(format = "txt") {
  return { format };
}

export function batchCleanupPayload(keepLatestTerminal = 20) {
  return { keep_latest_terminal: keepLatestTerminal };
}

export function batchCleanupMessage(data = {}) {
  return `已清理 ${data.deleted_count || 0} 个历史批次`;
}

export function batchDeleteSucceeded(responseData) {
  return Boolean(batchResponseData(responseData, {})?.deleted);
}

export function availableNovelsFromResponse(responseData, fallback = []) {
  return batchListResponseData(responseData, fallback);
}

export function nextSelectedNovelState({
  selectedNovelIds = [],
  itemConfigs = {},
  novelId,
}) {
  if (selectedNovelIds.includes(novelId)) {
    return {
      selectedNovelIds: selectedNovelIds.filter((id) => id !== novelId),
      itemConfigs,
    };
  }
  return {
    selectedNovelIds: [...selectedNovelIds, novelId],
    itemConfigs: ensureBatchItemConfig(itemConfigs, novelId),
  };
}

export function isTerminalBatch(status) {
  return ["completed", "completed_with_issues", "failed", "cancelled"].includes(
    status,
  );
}

export function batchProgressPercent(batch) {
  if (!batch.total_items || batch.total_items === 0) return 0;
  return Math.round((batch.completed_items / batch.total_items) * 100);
}

export function batchProgressClass(batch) {
  if (batch.status === "failed") return "error";
  if (batch.status === "completed_with_issues") return "warning";
  if (batch.status === "completed") return "success";
  return "";
}

export function formatTime(timestamp) {
  if (!timestamp) return "";
  try {
    const d = new Date(timestamp);
    if (Number.isNaN(d.getTime())) return timestamp;
    return d.toLocaleString("zh-CN", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return timestamp;
  }
}

export function formatNumber(value) {
  const numeric = Number(value || 0);
  return numeric.toLocaleString("zh-CN");
}

export function formatPercent(value) {
  const numeric = Number(value || 0);
  return `${Math.round(numeric * 100)}%`;
}

export function diagnosisLabel(category) {
  const labels = {
    failed_chapters: "章节失败",
    task_failed: "任务失败",
    publish_blocked: "发布阻断",
    completed_with_issues: "部分完成",
    stale_task: "任务停滞",
    ok: "正常",
  };
  return labels[category] || category;
}

export function selectedBatchItems(selectedNovelIds, itemConfigs = {}) {
  return selectedNovelIds.map((novelId) => ({
    novel_id: novelId,
    ...itemConfigs[novelId],
  }));
}

export function defaultBatchItemConfig() {
  return {
    scale: "short_story",
    total_chapters: 67,
    chapter_length: 3000,
    checkpoint_interval: 1,
    runtime_integrity_check_interval: 1,
    chapter_timeout_seconds: 600,
  };
}

export function ensureBatchItemConfig(itemConfigs, novelId) {
  if (itemConfigs[novelId]) return itemConfigs;
  return {
    ...itemConfigs,
    [novelId]: defaultBatchItemConfig(),
  };
}

export function batchItemConfigWithPreset(itemConfigs, novelId, scale, preset) {
  if (!preset) return itemConfigs;
  return {
    ...itemConfigs,
    [novelId]: {
      ...itemConfigs[novelId],
      scale,
      total_chapters: preset.total_chapters,
      chapter_length: preset.chapter_length,
    },
  };
}

export function batchItemConfigWithValue(itemConfigs, novelId, key, value) {
  return {
    ...itemConfigs,
    [novelId]: {
      ...(itemConfigs[novelId] || {}),
      [key]: value,
    },
  };
}

export function canSubmitBatchCreate({
  selectedNovelCount,
  loading,
  createGuardrailExceeded,
  needsLargeBatchConfirmation,
  confirmLargeBatch,
}) {
  if (selectedNovelCount === 0 || loading) return false;
  if (createGuardrailExceeded) return false;
  if (needsLargeBatchConfirmation && !confirmLargeBatch) return false;
  return true;
}

export function actionableBatchDiagnostics(batchDiagnostics) {
  return (batchDiagnostics?.items || []).filter((item) => {
    return item.error_category && item.error_category !== "ok";
  });
}

export function stripApiPrefix(target) {
  return target?.replace(/^\/api/, "") || "";
}

export function diagnosticNovelTarget(action) {
  if (action.novel_id) return `/novels/${action.novel_id}`;
  return stripApiPrefix(action.target);
}

export function readinessActionTargets(action) {
  if (action.action === "export_all_passed") {
    if (action.export_targets?.length > 0) {
      return { apiTargets: action.export_targets, novelTargets: [] };
    }
    if (action.novel_ids?.length > 0) {
      return {
        apiTargets: action.novel_ids.map(
          (novelId) => `/api/novels/${novelId}/publish-export?format=txt`,
        ),
        novelTargets: [],
      };
    }
  }

  if (
    (action.action === "view_warnings" || action.action === "view_blockers") &&
    action.novel_ids?.length > 0
  ) {
    return { apiTargets: [], novelTargets: [action.novel_ids[0]] };
  }

  return { apiTargets: [], novelTargets: [] };
}

export function batchFuseSummaryFromEvent(event = {}) {
  const eventType = event.event_type || "";
  if (
    eventType !== "item_integrity_fuse_tripped" &&
    eventType !== "batch_integrity_fuse_tripped"
  ) {
    return null;
  }
  const payload = event.payload || {};
  return {
    reason: payload.reason || event.message || "稿件结构熔断",
    trigger_chapter_number:
      payload.trigger_chapter_number === undefined ||
      payload.trigger_chapter_number === null
        ? null
        : Number(payload.trigger_chapter_number),
    completed_chapter_count: Number(payload.completed_chapter_count || 0),
    runtime_integrity_check_interval: Number(
      payload.runtime_integrity_check_interval || 1,
    ),
    cancelled_pending_items: Number(payload.cancelled_pending_items || 0),
    blocker_count: Number(payload.blocker_count || 0),
    issue_codes: Array.isArray(payload.issues)
      ? payload.issues
          .map((issue) => issue?.code)
          .filter(Boolean)
          .slice(0, 5)
      : [],
    repair_plan_target: safeApiTarget(payload.repair_plan_target),
    content_included: false,
  };
}

export function batchRepairSummaryFromEvent(event = {}) {
  if (event.repair_summary && typeof event.repair_summary === "object") {
    return normalizeBatchRepairSummary(event.repair_summary);
  }

  const eventType = event.event_type || "";
  const payload = event.payload || {};
  if (eventType === "batch_retry_blocked") {
    const first = Array.isArray(payload.blocked_novels)
      ? payload.blocked_novels[0]
      : null;
    const summary = normalizeBatchRepairSummary({
      reason: payload.reason || event.message || "重试前仍有阻断项",
      novel_id: first?.novel_id || "",
      repair_plan_target: first?.repair_plan_target || "",
      blocker_count: first?.blocker_count || 0,
      issue_codes: Array.isArray(first?.issues)
        ? first.issues.map((issue) => issue?.code).filter(Boolean)
        : [],
    });
    return summary.repair_plan_target ? summary : null;
  }

  const fuseSummary = batchFuseSummaryFromEvent(event);
  if (fuseSummary?.repair_plan_target) {
    return normalizeBatchRepairSummary({
      reason: fuseSummary.reason,
      repair_plan_target: fuseSummary.repair_plan_target,
      blocker_count: fuseSummary.blocker_count,
      issue_codes: fuseSummary.issue_codes,
    });
  }

  return null;
}

export function normalizeBatchRepairSummary(value = null) {
  if (!value || typeof value !== "object") return null;
  const target = safeApiTarget(value.repair_plan_target);
  return {
    reason: value.reason || "先查看修复计划",
    novel_id: value.novel_id || "",
    repair_plan_target: target,
    blocker_count: Number(value.blocker_count || 0),
    issue_codes: Array.isArray(value.issue_codes)
      ? value.issue_codes.filter(Boolean).slice(0, 5)
      : [],
    content_included: false,
  };
}

export function safeApiTarget(target = "") {
  const value = String(target || "");
  if (!value.startsWith("/api/")) return "";
  const lower = value.toLowerCase();
  if (
    lower.includes("api_key") ||
    lower.includes("token=") ||
    lower.includes("authorization") ||
    lower.includes("bearer")
  ) {
    return "";
  }
  return value;
}

export function batchFuseSummaryText(summary = null) {
  if (!summary) return "";
  const parts = [];
  if (summary.trigger_chapter_number) {
    parts.push(`触发章节 #${summary.trigger_chapter_number}`);
  } else if (summary.completed_chapter_count) {
    parts.push(`已完成 ${summary.completed_chapter_count} 章时触发`);
  }
  if (summary.blocker_count) {
    parts.push(`结构 blocker ${summary.blocker_count} 个`);
  }
  if (summary.cancelled_pending_items) {
    parts.push(`已取消剩余 ${summary.cancelled_pending_items} 个条目`);
  }
  return parts.join("；");
}
