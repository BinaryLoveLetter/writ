export {
  buildEventTypeOptions,
  eventTypeText,
  formatDateTime,
  formatTime,
  itemStatusText,
  progressLabel,
  shortTaskId,
  statusText,
  taskTypeText,
} from "./taskCenterDisplay";

export {
  buildTaskEventsRequestPath,
  buildTaskEventsState,
  buildTimelineSummary,
  defaultTaskEventPagination,
  EVENT_PAGE_SIZE,
  eventSortTime,
  filterTaskEvents,
  hasTaskEventFilters,
  nextTaskEventsOffset,
  normalizeTaskEvent,
  normalizeTaskEventPagination,
  normalizeTaskEventsPayload,
  taskEventsPayloadFromResponse,
} from "./taskCenterEvents";

export const TERMINAL_STATUSES = new Set([
  "completed",
  "completed_with_issues",
  "failed",
  "cancelled",
]);

export function normalizedProgress(task) {
  const value = Number(task.progress_percent || 0);
  return Math.max(0, Math.min(100, value));
}

export function normalizeTasksPayload(payload) {
  const rawTasks = Array.isArray(payload) ? payload : payload?.items || [];
  return rawTasks.map(normalizeTask);
}

export function taskCenterResponseData(responseData, fallback = null) {
  if (Object.prototype.hasOwnProperty.call(responseData || {}, "data")) {
    return responseData.data ?? fallback;
  }
  return responseData ?? fallback;
}

export function tasksFromResponse(responseData) {
  return normalizeTasksPayload(taskCenterResponseData(responseData, []));
}

export function checkpointsFromResponse(responseData) {
  const checkpoints = taskCenterResponseData(responseData, []);
  return Array.isArray(checkpoints) ? checkpoints : [];
}

export function terminalTaskNeedsAttention(task = {}) {
  return Boolean(
    Number(task.failed_chapters || 0) > 0 ||
    Number(task.error_count || 0) > 0 ||
    task.next_action_summary?.requires_operator_action,
  );
}

export function taskVisibleInOverview(task = {}) {
  return !task.is_done || terminalTaskNeedsAttention(task);
}

export function visibleTasksForOverview(tasks = [], showFinished = false) {
  return showFinished
    ? [...tasks]
    : tasks.filter((task) => taskVisibleInOverview(task));
}

export function hiddenFinishedTaskCount(tasks = []) {
  return tasks.filter(
    (task) => task.is_done && !terminalTaskNeedsAttention(task),
  ).length;
}

export function filterByNovelId(items = [], novelId = "") {
  return items.filter(
    (item) => !novelId || !item.novel_id || item.novel_id === novelId,
  );
}

export function orphanCheckpointsForTasks(checkpoints = [], tasks = []) {
  return checkpoints.filter(
    (checkpoint) => !tasks.some((task) => task.task_id === checkpoint.task_id),
  );
}

export function buildTaskMonitorRequestPath({ novelId = "" } = {}) {
  const params = new URLSearchParams();
  if (novelId) params.set("novel_id", novelId);
  const query = params.toString();
  return query ? `/generator/task-monitor?${query}` : "/generator/task-monitor";
}

export function monitorHealthStatus(monitorSummary) {
  return (
    monitorSummary?.health || {
      level: "ok",
      label: "稳定",
      message: "暂无监控数据",
    }
  );
}

export function monitorMetricRows(monitorSummary) {
  const metricValue = (key) => Number(monitorSummary?.summary?.[key] || 0);
  const nextActionCount =
    metricValue("operator_action_tasks") +
    metricValue("next_batch_ready_tasks");
  const rows = [
    {
      key: "active_tasks",
      label: "活跃",
      value: metricValue("active_tasks"),
    },
    {
      key: "failed_tasks",
      label: "失败",
      value: metricValue("failed_tasks"),
    },
    {
      key: "stale_tasks",
      label: "超时",
      value: metricValue("stale_tasks"),
    },
    {
      key: "recoverable_tasks",
      label: "可恢复",
      value: metricValue("recoverable_tasks"),
    },
    {
      key: "error_events",
      label: "错误事件",
      value: metricValue("error_events"),
    },
  ];
  if (nextActionCount > 0) {
    rows.push({
      key: "next_actions",
      label: "下一步",
      value: nextActionCount,
    });
  }
  return rows;
}

export function monitorAttentionRows(monitorSummary, tasks = []) {
  const attentionItems = Array.isArray(monitorSummary?.attention_items)
    ? monitorSummary.attention_items.slice(0, 4)
    : [];
  return attentionItems.map((item) => ({
    item,
    task: tasks.find(
      (task) =>
        task.task_type === item.task_type && task.task_id === item.task_id,
    ),
  }));
}

export function normalizeMonitorPayload(payload) {
  const data = payload || {};
  return {
    health: data.health || {
      level: "ok",
      label: "稳定",
      message: "暂无需要处理的后台任务",
    },
    summary: data.summary || {},
    attention_items: Array.isArray(data.attention_items)
      ? data.attention_items.map(normalizeMonitorAttentionItem)
      : [],
    recent_problem_events: Array.isArray(data.recent_problem_events)
      ? data.recent_problem_events
      : [],
    content_included: false,
  };
}

export function monitorSummaryFromResponse(responseData) {
  return normalizeMonitorPayload(taskCenterResponseData(responseData, {}));
}

export function normalizeTask(task = {}) {
  const summary = task.summary || {};
  const controls = task.controls || {};
  const isRevisionBatch = task.task_type === "low_score_revision_batch";
  const isBatchGeneration = task.task_type === "batch_generation";
  return {
    ...task,
    task_type: task.task_type || "generation",
    is_done:
      task.is_done ?? task.is_terminal ?? TERMINAL_STATUSES.has(task.status),
    controls,
    completed_chapters: isRevisionBatch
      ? Number(summary.completed_count || 0)
      : isBatchGeneration
        ? Number(summary.completed_items || 0)
        : Number(summary.completed_chapters ?? task.completed_chapters ?? 0),
    total_chapters: isRevisionBatch
      ? Number(summary.total_items || 0)
      : isBatchGeneration
        ? Number(summary.total_items || 0)
        : Number(summary.total_chapters ?? task.total_chapters ?? 0),
    failed_chapters: isRevisionBatch
      ? Number(summary.failed_count || 0)
      : isBatchGeneration
        ? Number(summary.failed_items || 0)
        : Number(summary.failed_chapters ?? task.failed_chapters ?? 0),
    skipped_count: Number(summary.skipped_count || 0),
    pending_count: Number(summary.pending_count ?? summary.pending_items ?? 0),
    cancelled_items: Number(summary.cancelled_items || 0),
    current_chapter: summary.current_chapter ?? task.current_chapter,
    estimated_time_remaining:
      summary.estimated_time_remaining ?? task.estimated_time_remaining,
    seconds_since_update:
      summary.seconds_since_update ?? task.seconds_since_update,
    is_stale: Boolean(summary.is_stale ?? task.is_stale),
    has_checkpoint: Boolean(summary.has_checkpoint ?? task.has_checkpoint),
    checkpoint_completed_chapters: Number(
      summary.checkpoint_completed_chapters ??
        task.checkpoint_completed_chapters ??
        0,
    ),
    checkpoint_total_chapters: Number(
      summary.checkpoint_total_chapters ?? task.checkpoint_total_chapters ?? 0,
    ),
    event_count: Number(summary.event_count ?? task.event_count ?? 0),
    warning_count: Number(summary.warning_count ?? task.warning_count ?? 0),
    error_count: Number(summary.error_count ?? task.error_count ?? 0),
    next_action_summary: normalizeNextActionSummary(task.next_action_summary),
    fuse_summary: normalizeFuseSummary(task.fuse_summary),
    failed_chapter_numbers:
      summary.failed_chapter_numbers ?? task.failed_chapter_numbers ?? [],
    recent_events: task.recent_events ?? [],
    llm_calls_performed: Number(summary.llm_calls_performed || 0),
    max_llm_calls: Number(summary.max_llm_calls || 0),
  };
}

export function normalizeFuseSummary(value = null) {
  if (!value || typeof value !== "object") return null;
  const reason = String(value.reason || "").trim();
  return {
    reason: reason || "稿件结构熔断",
    trigger_chapter_number:
      value.trigger_chapter_number === undefined ||
      value.trigger_chapter_number === null
        ? null
        : Number(value.trigger_chapter_number),
    completed_chapter_count: Number(value.completed_chapter_count || 0),
    runtime_integrity_check_interval: Number(
      value.runtime_integrity_check_interval || 1,
    ),
    cancelled_pending_items: Number(value.cancelled_pending_items || 0),
    blocker_count: Number(value.blocker_count || 0),
    issue_codes: Array.isArray(value.issue_codes)
      ? value.issue_codes.filter(Boolean).slice(0, 5)
      : [],
    repair_plan_target: safeApiTarget(value.repair_plan_target),
    content_included: false,
  };
}

function safeApiTarget(target = "") {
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

export function normalizeMonitorAttentionItem(item = {}) {
  const nextActionSummary = normalizeNextActionSummary(
    item.next_action_summary,
  );
  if (!nextActionSummary) return { ...item };
  return {
    ...item,
    next_action_summary: nextActionSummary,
  };
}

export function normalizeNextActionSummary(value = null) {
  if (!value || typeof value !== "object") return null;
  const action = String(value.action || "").trim();
  const label = String(value.label || "").trim();
  const message = String(value.message || "").trim();
  const severity = String(value.severity || "info").trim();
  const allowedSeverities = new Set([
    "error",
    "warning",
    "success",
    "active",
    "info",
  ]);
  if (!action && !label && !message) return null;
  return {
    action,
    label: label || "下一步",
    message,
    severity: allowedSeverities.has(severity) ? severity : "info",
    requires_operator_action: Boolean(value.requires_operator_action),
    start_next_batch_allowed: Boolean(value.start_next_batch_allowed),
    content_included: false,
  };
}

export function failedNumbers(task) {
  return Array.isArray(task.failed_chapter_numbers)
    ? task.failed_chapter_numbers
    : [];
}

export function recentEvents(task) {
  return Array.isArray(task.recent_events) ? task.recent_events : [];
}

export function canPause(task) {
  if (task.controls && "can_pause" in task.controls)
    return Boolean(task.controls.can_pause);
  return (
    task.can_control !== false &&
    !task.is_done &&
    ["running", "pending"].includes(task.status)
  );
}

export function canContinue(task) {
  if (
    task.controls &&
    "can_resume" in task.controls &&
    task.task_type !== "low_score_revision_batch"
  ) {
    return Boolean(task.controls.can_resume);
  }
  return (
    task.can_control !== false && !task.is_done && task.status === "paused"
  );
}

export function canCancel(task) {
  if (task.controls && "can_cancel" in task.controls)
    return Boolean(task.controls.can_cancel);
  return (
    task.can_control !== false &&
    !task.is_done &&
    !TERMINAL_STATUSES.has(task.status)
  );
}

export function canResumeTask(task) {
  return (
    task.task_type === "low_score_revision_batch" &&
    Boolean(task.controls?.can_resume)
  );
}

export function canRetryTask(task) {
  if (task.task_type === "low_score_revision_batch")
    return Boolean(task.controls?.can_retry);
  return Boolean(task.controls?.can_retry);
}

export function retryActionText(task) {
  if (task.task_type === "batch_generation") return "重试失败作品";
  return task.task_type === "low_score_revision_batch"
    ? "重试失败项"
    : "恢复断点";
}

export function normalizeApiPath(path = "") {
  if (!path) return "";
  return path.startsWith("/api/") ? path.slice(4) : path;
}

export function taskDetailKey(task) {
  return `${task.task_type || "generation"}:${task.task_id}`;
}

export function detailTaskType(task) {
  return encodeURIComponent(task.task_type || "generation");
}

export function taskDetailRequestPath(task) {
  return `/generator/task-snapshots/${detailTaskType(task)}/${encodeURIComponent(task.task_id)}`;
}

export function removeTaskDetail(taskDetails = {}, task) {
  const next = { ...taskDetails };
  delete next[taskDetailKey(task)];
  return next;
}

export function withTaskDetail(taskDetails = {}, task, detail) {
  return {
    ...taskDetails,
    [taskDetailKey(task)]: detail,
  };
}

export function taskDetailResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function routeForAction(action, task) {
  const routes = task.routes || {};
  if (action === "continue")
    return normalizeApiPath(
      routes.resume ||
        routes.continue ||
        `/api/generator/continue/${task.task_id}`,
    );
  if (action === "retry")
    return normalizeApiPath(
      routes.retry || routes.resume || `/api/generator/resume/${task.task_id}`,
    );
  if (action === "resume") return normalizeApiPath(routes.resume);
  return normalizeApiPath(
    routes[action] || `/api/generator/${action}/${task.task_id}`,
  );
}

export function bodyForAction(action, task) {
  if (task.task_type !== "low_score_revision_batch") return undefined;
  if (action === "cancel") return { confirm_cancel: true };
  if (action === "resume") return { confirm_resume: true };
  return undefined;
}
