export const EVENT_TYPE_LABELS = {
  task_started: "启动",
  task_running: "运行",
  task_resumed: "断点恢复",
  task_paused: "暂停",
  task_continued: "继续",
  task_cancel_requested: "取消请求",
  task_cancelled: "取消",
  task_failed: "失败",
  task_completed: "完成",
  chapter_completed: "章节完成",
  chapter_failed: "章节失败",
  item_integrity_fuse_tripped: "作品熔断",
  batch_integrity_fuse_tripped: "批次熔断",
  batch_started: "批次启动",
  batch_completed: "批次完成",
  batch_cancelled: "批次取消",
  batch_paused: "批次暂停",
  batch_resumed: "批次恢复",
  item_started: "作品启动",
  item_completed: "作品完成",
  item_failed: "作品失败",
  item_task_created: "生成任务创建",
  item_task_resumed: "生成任务恢复",
  revision_batch_pending: "修订等待",
  revision_batch_prepared: "修订准备",
  revision_batch_started: "修订启动",
  revision_batch_running: "修订运行",
  revision_batch_completed: "修订完成",
  revision_batch_completed_with_issues: "修订有问题",
  revision_batch_failed: "修订失败",
  revision_batch_cancel_requested: "修订取消中",
  revision_batch_cancelled: "修订取消",
  revision_batch_retry_failed: "重试失败项",
  revision_batch_resumed: "修订恢复",
  revision_item_running: "章节修订中",
  revision_item_completed: "章节修订完成",
  revision_item_failed: "章节修订失败",
  revision_item_skipped: "章节跳过",
};

const ITEM_STATUS_LABELS = {
  pending: "待处理",
  running: "运行中",
  completed: "已完成",
  failed: "失败",
  skipped: "已跳过",
};

const TASK_TYPE_LABELS = {
  generation: "生成",
  batch_generation: "批量生成",
  low_score_revision_batch: "修订批次",
};

const STATUS_LABELS = {
  pending: "等待中",
  running: "运行中",
  paused: "已暂停",
  cancel_requested: "取消中",
  completed: "已完成",
  completed_with_issues: "带问题完成",
  failed: "失败",
  cancelled: "已取消",
};

export function buildEventTypeOptions(events = []) {
  const types = new Set(Object.keys(EVENT_TYPE_LABELS));
  for (const event of events) {
    if (event.event_type) types.add(event.event_type);
  }
  return Array.from(types);
}

export function eventTypeText(type) {
  return EVENT_TYPE_LABELS[type] || type || "事件";
}

export function itemStatusText(status) {
  return ITEM_STATUS_LABELS[status] || status || "未知";
}

export function shortTaskId(taskId = "") {
  if (!taskId || taskId.length <= 12) return taskId;
  return `${taskId.slice(0, 8)}...${taskId.slice(-4)}`;
}

export function taskTypeText(taskType) {
  return TASK_TYPE_LABELS[taskType] || "任务";
}

export function progressLabel(task) {
  if (task.task_type === "batch_generation") return "作品";
  return task.task_type === "low_score_revision_batch" ? "条目" : "章节";
}

export function statusText(status) {
  return STATUS_LABELS[status] || status || "未知";
}

export function formatTime(seconds) {
  if (!seconds) return "--";
  if (seconds < 60) return `${seconds}秒`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`;
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  return `${hours}小时${mins}分钟`;
}

export function formatDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}
