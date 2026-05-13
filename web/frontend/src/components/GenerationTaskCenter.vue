<template>
  <section class="task-center gothic-card" aria-label="生成任务中心">
    <div class="task-center-header">
      <div>
        <h3 class="cinnabar-text">生成任务中心</h3>
        <p>后台生成、批量修订、断点恢复和失败章节</p>
      </div>
      <button
        class="btn-gothic btn-small"
        :disabled="loading"
        aria-label="刷新任务"
        @click="refreshTasks"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && filteredTasks.length === 0" class="task-empty">
      正在加载任务...
    </div>

    <div
      v-else-if="
        filteredTasks.length === 0 &&
        filteredCheckpoints.length === 0 &&
        !showTaskTimeline &&
        !monitorSummary
      "
      class="task-empty"
    >
      当前小说暂无后台任务或可恢复断点。
    </div>

    <div
      v-if="monitorSummary"
      class="task-monitor"
      :class="monitorHealth.level"
      data-testid="task-monitor"
    >
      <div class="monitor-header">
        <div>
          <h4>任务监控摘要</h4>
          <p>{{ monitorHealth.message }}</p>
        </div>
        <span class="monitor-health" :class="monitorHealth.level">{{
          monitorHealth.label
        }}</span>
      </div>
      <div class="monitor-metrics">
        <div>
          <strong>{{ monitorMetric("active_tasks") }}</strong
          ><span>活跃</span>
        </div>
        <div>
          <strong>{{ monitorMetric("failed_tasks") }}</strong
          ><span>失败</span>
        </div>
        <div>
          <strong>{{ monitorMetric("stale_tasks") }}</strong
          ><span>超时</span>
        </div>
        <div>
          <strong>{{ monitorMetric("recoverable_tasks") }}</strong
          ><span>可恢复</span>
        </div>
        <div>
          <strong>{{ monitorMetric("error_events") }}</strong
          ><span>错误事件</span>
        </div>
      </div>
      <div v-if="monitorAttentionItems.length > 0" class="monitor-attention">
        <div
          v-for="item in monitorAttentionItems"
          :key="item.id || `${item.task_type}-${item.task_id}`"
          class="monitor-attention-item"
          :class="item.severity"
        >
          <span>{{ taskTypeText(item.task_type) }}</span>
          <span>{{ statusText(item.status) }}</span>
          <small>{{ item.reasons.join(" / ") }}</small>
          <button
            v-if="attentionTask(item)"
            class="btn-gothic btn-small"
            type="button"
            @click="toggleTaskDetail(attentionTask(item))"
          >
            查看
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showTaskTimeline"
      class="task-event-timeline"
      data-testid="task-event-timeline"
    >
      <div class="timeline-header">
        <h4>任务事件时间线</h4>
        <div class="timeline-stats">
          <span
            >事件 {{ timelineSummary.event_count }} /
            {{ timelineSummary.total_event_count }}</span
          >
          <span v-if="timelineSummary.warning_count"
            >警告 {{ timelineSummary.warning_count }}</span
          >
          <span v-if="timelineSummary.error_count"
            >错误 {{ timelineSummary.error_count }}</span
          >
        </div>
      </div>
      <div class="timeline-controls">
        <select
          v-model="eventTimeRangeFilter"
          aria-label="筛选事件时间范围"
          data-testid="event-time-range-filter"
          @change="refreshTaskEvents"
        >
          <option value="1h">最近1小时</option>
          <option value="24h">最近24小时</option>
          <option value="all">全部时间</option>
        </select>
        <select
          v-model="eventTaskTypeFilter"
          aria-label="筛选任务类型"
          data-testid="event-task-type-filter"
          @change="refreshTaskEvents"
        >
          <option value="">全部任务</option>
          <option value="generation">生成</option>
          <option value="low_score_revision_batch">修订批次</option>
        </select>
        <select
          v-model="eventSeverityFilter"
          aria-label="筛选事件级别"
          data-testid="event-severity-filter"
          @change="refreshTaskEvents"
        >
          <option value="">全部级别</option>
          <option value="info">信息</option>
          <option value="warning">警告</option>
          <option value="error">错误</option>
        </select>
        <select
          v-model="eventTypeFilter"
          aria-label="筛选事件类型"
          data-testid="event-type-filter"
          @change="refreshTaskEvents"
        >
          <option value="">全部事件</option>
          <option v-for="type in eventTypeOptions" :key="type" :value="type">
            {{ eventTypeText(type) }}
          </option>
        </select>
        <button
          v-if="hasEventFilters"
          class="btn-gothic btn-small"
          type="button"
          aria-label="清空事件筛选"
          data-testid="clear-event-filters"
          @click="clearEventFilters"
        >
          清空
        </button>
      </div>
      <div v-if="visibleTaskEvents.length > 0" class="timeline-list">
        <div
          v-for="event in visibleTaskEvents"
          :key="
            event.id ||
            `${event.task_type}-${event.event_type}-${event.created_at}`
          "
          class="timeline-event"
          :class="event.severity"
        >
          <span class="timeline-type" :class="event.task_type">{{
            taskTypeText(event.task_type)
          }}</span>
          <span class="timeline-event-type">{{
            eventTypeText(event.event_type)
          }}</span>
          <span v-if="event.chapter_number" class="timeline-chapter"
            >#{{ event.chapter_number }}</span
          >
          <small>{{ event.message }}</small>
          <time v-if="event.created_at">{{
            formatDateTime(event.created_at)
          }}</time>
        </div>
      </div>
      <div v-else class="timeline-empty">没有匹配事件</div>
      <div v-if="taskEventPagination.has_more" class="timeline-footer">
        <button
          class="btn-gothic btn-small"
          type="button"
          :disabled="eventLoading"
          data-testid="load-more-events"
          @click="loadMoreTaskEvents"
        >
          {{ eventLoading ? "加载中..." : "查看更多事件" }}
        </button>
        <span
          >已显示 {{ taskEvents.length }} /
          {{ taskEventPagination.total_count }}</span
        >
      </div>
    </div>

    <div v-if="filteredTasks.length > 0" class="task-list">
      <div v-for="task in filteredTasks" :key="task.task_id" class="task-row">
        <div class="task-main">
          <div class="task-title-line">
            <span class="task-type" :class="task.task_type">{{
              taskTypeText(task.task_type)
            }}</span>
            <span class="task-title">任务 {{ shortTaskId(task.task_id) }}</span>
            <span class="task-status" :class="task.status">{{
              statusText(task.status)
            }}</span>
            <span
              v-if="task.persisted"
              class="task-status persisted"
              data-testid="task-persisted-badge"
              >已落库</span
            >
            <span
              v-if="task.recovered_from_db"
              class="task-status recovered"
              data-testid="task-recovered-badge"
              >重启恢复</span
            >
            <span
              v-if="task.is_stale"
              class="task-status stale"
              data-testid="task-stale-badge"
              >心跳超时</span
            >
          </div>
          <div class="task-progress">
            <div
              class="task-progress-fill"
              :style="{ width: normalizedProgress(task) + '%' }"
            ></div>
            <span>{{ normalizedProgress(task).toFixed(1) }}%</span>
          </div>
          <div class="task-meta">
            <span
              >{{ progressLabel(task) }} {{ task.completed_chapters || 0 }}/{{
                task.total_chapters || 0
              }}</span
            >
            <span v-if="task.failed_chapters > 0" class="task-error"
              >失败 {{ task.failed_chapters }}</span
            >
            <span v-if="task.skipped_count > 0"
              >跳过 {{ task.skipped_count }}</span
            >
            <span v-if="task.pending_count > 0"
              >待处理 {{ task.pending_count }}</span
            >
            <span v-if="task.current_chapter"
              >当前第 {{ task.current_chapter }} 章</span
            >
            <span v-if="task.estimated_time_remaining"
              >剩余 {{ formatTime(task.estimated_time_remaining) }}</span
            >
            <span
              v-if="
                task.seconds_since_update !== null &&
                task.seconds_since_update !== undefined
              "
              >更新 {{ formatTime(task.seconds_since_update) }}前</span
            >
            <span v-if="task.has_checkpoint" class="task-checkpoint"
              >断点 {{ task.checkpoint_completed_chapters || 0 }}/{{
                task.checkpoint_total_chapters || task.total_chapters || 0
              }}
              章</span
            >
            <span v-if="task.llm_calls_performed" class="task-checkpoint"
              >LLM {{ task.llm_calls_performed }}/{{
                task.max_llm_calls || task.llm_calls_performed
              }}</span
            >
          </div>
          <div v-if="task.error_message" class="task-error-message">
            {{ task.error_message }}
          </div>
          <div
            v-if="task.recovery_hint"
            class="task-recovery-hint"
            data-testid="task-recovery-hint"
          >
            {{ task.recovery_hint }}
          </div>
          <div
            v-if="task.event_count"
            class="task-diagnostics"
            data-testid="task-diagnostics"
          >
            <div class="diagnostics-summary">
              <span>事件 {{ task.event_count }}</span>
              <span v-if="task.warning_count"
                >警告 {{ task.warning_count }}</span
              >
              <span v-if="task.error_count">错误 {{ task.error_count }}</span>
            </div>
            <div
              v-if="recentEvents(task).length > 0"
              class="diagnostics-events"
            >
              <div
                v-for="event in recentEvents(task)"
                :key="event.id || `${event.event_type}-${event.created_at}`"
                class="diagnostic-event"
                :class="event.severity"
              >
                <span>{{ eventTypeText(event.event_type) }}</span>
                <span v-if="event.chapter_number"
                  >#{{ event.chapter_number }}</span
                >
                <small>{{ event.message }}</small>
              </div>
            </div>
          </div>
          <div v-if="failedNumbers(task).length > 0" class="failed-chapters">
            <span class="failed-label">失败章节</span>
            <button
              v-for="chapterNumber in failedNumbers(task)"
              :key="chapterNumber"
              class="chapter-pill"
              :aria-label="`打开第${chapterNumber}章`"
              @click="$emit('open-chapter-number', chapterNumber)"
            >
              #{{ chapterNumber }}
            </button>
          </div>
          <div
            v-if="detailFor(task)"
            class="task-detail-panel"
            data-testid="task-detail-panel"
          >
            <template v-if="task.task_type === 'low_score_revision_batch'">
              <div class="detail-summary">
                <span>批次条目 {{ detailItems(task).length }}</span>
                <span v-if="detailSummary(task).failed_count"
                  >失败 {{ detailSummary(task).failed_count }}</span
                >
                <span v-if="detailSummary(task).pending_count"
                  >待处理 {{ detailSummary(task).pending_count }}</span
                >
              </div>
              <div class="detail-items">
                <div
                  v-for="item in detailItems(task)"
                  :key="`${task.task_id}-${item.chapter_number}-${item.execution_status}`"
                  class="detail-item"
                  :class="item.execution_status"
                >
                  <span>#{{ item.chapter_number }}</span>
                  <span>{{ item.title || "未命名章节" }}</span>
                  <span>{{ itemStatusText(item.execution_status) }}</span>
                  <small v-if="item.error">{{ item.error }}</small>
                  <button
                    v-if="item.chapter_number"
                    class="chapter-pill"
                    :aria-label="`打开第${item.chapter_number}章`"
                    @click="$emit('open-chapter-number', item.chapter_number)"
                  >
                    打开
                  </button>
                </div>
              </div>
            </template>
            <template v-else>
              <div class="detail-summary">
                <span>事件 {{ generationEvents(task).length }}</span>
                <span v-if="detailSummary(task).error_count"
                  >错误 {{ detailSummary(task).error_count }}</span
                >
                <span v-if="detailSummary(task).warning_count"
                  >警告 {{ detailSummary(task).warning_count }}</span
                >
              </div>
              <div class="detail-items">
                <div
                  v-for="event in generationEvents(task)"
                  :key="event.id || `${event.event_type}-${event.created_at}`"
                  class="detail-item"
                  :class="event.severity"
                >
                  <span>{{ eventTypeText(event.event_type) }}</span>
                  <span v-if="event.chapter_number"
                    >#{{ event.chapter_number }}</span
                  >
                  <small>{{ event.message }}</small>
                </div>
              </div>
            </template>
          </div>
        </div>

        <div class="task-actions">
          <button
            class="btn-gothic btn-small"
            :disabled="detailLoadingTaskId === task.task_id"
            aria-label="查看任务详情"
            @click="toggleTaskDetail(task)"
          >
            {{ detailButtonText(task) }}
          </button>
          <button
            v-if="canPause(task)"
            class="btn-gothic btn-small"
            :disabled="actionTaskId === task.task_id"
            aria-label="暂停任务"
            @click="postTaskAction('pause', task)"
          >
            暂停
          </button>
          <button
            v-if="canContinue(task)"
            class="btn-gothic btn-small btn-primary"
            :disabled="actionTaskId === task.task_id"
            aria-label="继续任务"
            @click="postTaskAction('continue', task)"
          >
            继续
          </button>
          <button
            v-if="canCancel(task)"
            class="btn-gothic btn-small btn-danger"
            :disabled="actionTaskId === task.task_id"
            aria-label="取消任务"
            @click="postTaskAction('cancel', task)"
          >
            取消
          </button>
          <button
            v-if="canResumeTask(task)"
            class="btn-gothic btn-small btn-primary"
            :disabled="actionTaskId === task.task_id"
            aria-label="恢复任务"
            @click="postTaskAction('resume', task)"
          >
            恢复任务
          </button>
          <button
            v-if="canRetryTask(task)"
            class="btn-gothic btn-small"
            :disabled="actionTaskId === task.task_id"
            :aria-label="retryActionText(task)"
            @click="postTaskAction('retry', task)"
          >
            {{ retryActionText(task) }}
          </button>
          <button
            v-else-if="checkpointForTask(task.task_id)"
            class="btn-gothic btn-small"
            :disabled="actionTaskId === task.task_id"
            aria-label="恢复断点"
            @click="resumeCheckpoint(task.task_id)"
          >
            恢复断点
          </button>
        </div>
      </div>
    </div>

    <div v-if="orphanCheckpoints.length > 0" class="checkpoint-block">
      <h4>可恢复断点</h4>
      <div class="checkpoint-list">
        <div
          v-for="checkpoint in orphanCheckpoints"
          :key="checkpoint.task_id"
          class="checkpoint-row"
        >
          <div>
            <div class="checkpoint-title">
              任务 {{ shortTaskId(checkpoint.task_id) }}
            </div>
            <div class="checkpoint-meta">
              已完成 {{ checkpoint.completed_chapters || 0 }}/{{
                checkpoint.total_chapters || 0
              }}
              章
              <span v-if="checkpoint.saved_at">
                · {{ formatDateTime(checkpoint.saved_at) }}</span
              >
            </div>
          </div>
          <button
            class="btn-gothic btn-small btn-primary"
            :disabled="actionTaskId === checkpoint.task_id"
            aria-label="恢复断点"
            @click="resumeCheckpoint(checkpoint.task_id)"
          >
            恢复
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const emit = defineEmits(["open-chapter-number", "task-changed"]);

const tasks = ref([]);
const checkpoints = ref([]);
const taskEvents = ref([]);
const taskEventPagination = ref({
  limit: 6,
  offset: 0,
  returned_count: 0,
  total_count: 0,
  has_more: false,
  next_offset: null,
});
const monitorSummary = ref(null);
const loading = ref(false);
const eventLoading = ref(false);
const actionTaskId = ref("");
const detailLoadingTaskId = ref("");
const taskDetails = ref({});
const eventTimeRangeFilter = ref("all");
const eventTaskTypeFilter = ref("");
const eventSeverityFilter = ref("");
const eventTypeFilter = ref("");

const EVENT_PAGE_SIZE = 6;

const terminalStatuses = new Set([
  "completed",
  "completed_with_issues",
  "failed",
  "cancelled",
]);
const eventTypeLabels = {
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

const filteredTasks = computed(() =>
  tasks.value.filter(
    (task) =>
      !props.novelId || !task.novel_id || task.novel_id === props.novelId,
  ),
);

const filteredCheckpoints = computed(() =>
  checkpoints.value.filter(
    (checkpoint) =>
      !props.novelId ||
      !checkpoint.novel_id ||
      checkpoint.novel_id === props.novelId,
  ),
);

const filteredTaskEvents = computed(() =>
  taskEvents.value.filter((event) => {
    if (props.novelId && event.novel_id && event.novel_id !== props.novelId)
      return false;
    if (
      eventTaskTypeFilter.value &&
      event.task_type !== eventTaskTypeFilter.value
    )
      return false;
    if (
      eventSeverityFilter.value &&
      event.severity !== eventSeverityFilter.value
    )
      return false;
    if (eventTypeFilter.value && event.event_type !== eventTypeFilter.value)
      return false;
    return true;
  }),
);

const visibleTaskEvents = computed(() => filteredTaskEvents.value);

const hasEventFilters = computed(() =>
  Boolean(
    eventTaskTypeFilter.value ||
    eventSeverityFilter.value ||
    eventTypeFilter.value ||
    eventTimeRangeFilter.value !== "all",
  ),
);

const showTaskTimeline = computed(
  () =>
    taskEvents.value.length > 0 ||
    filteredTaskEvents.value.length > 0 ||
    hasEventFilters.value,
);

const eventTypeOptions = computed(() => {
  const types = new Set(Object.keys(eventTypeLabels));
  for (const event of taskEvents.value) {
    if (event.event_type) types.add(event.event_type);
  }
  return Array.from(types);
});

const timelineSummary = computed(() => {
  const summary = {
    event_count: filteredTaskEvents.value.length,
    total_event_count: Number(
      taskEventPagination.value.total_count || filteredTaskEvents.value.length,
    ),
    warning_count: 0,
    error_count: 0,
  };
  for (const event of filteredTaskEvents.value) {
    if (event.severity === "warning") summary.warning_count += 1;
    if (event.severity === "error") summary.error_count += 1;
  }
  return summary;
});

const monitorHealth = computed(
  () =>
    monitorSummary.value?.health || {
      level: "ok",
      label: "稳定",
      message: "暂无监控数据",
    },
);

const monitorAttentionItems = computed(() =>
  Array.isArray(monitorSummary.value?.attention_items)
    ? monitorSummary.value.attention_items.slice(0, 4)
    : [],
);

const orphanCheckpoints = computed(() =>
  filteredCheckpoints.value.filter(
    (checkpoint) =>
      !filteredTasks.value.some((task) => task.task_id === checkpoint.task_id),
  ),
);

function normalizedProgress(task) {
  const value = Number(task.progress_percent || 0);
  return Math.max(0, Math.min(100, value));
}

function normalizeTasksPayload(payload) {
  const rawTasks = Array.isArray(payload) ? payload : payload?.items || [];
  return rawTasks.map(normalizeTask);
}

function normalizeTaskEventsPayload(payload) {
  const rawEvents = Array.isArray(payload) ? payload : payload?.events || [];
  return rawEvents
    .map(normalizeTaskEvent)
    .sort((a, b) => eventSortTime(b) - eventSortTime(a));
}

function normalizeTaskEventPagination(payload, eventCount = 0) {
  const pagination = payload?.pagination || {};
  return {
    limit: Number(pagination.limit || EVENT_PAGE_SIZE),
    offset: Number(pagination.offset || 0),
    returned_count: Number(pagination.returned_count ?? eventCount),
    total_count: Number(pagination.total_count ?? eventCount),
    has_more: Boolean(pagination.has_more),
    next_offset: pagination.next_offset ?? null,
  };
}

function applyTaskEventsPayload(payload, { append = false } = {}) {
  const nextEvents = normalizeTaskEventsPayload(payload);
  taskEvents.value = append ? [...taskEvents.value, ...nextEvents] : nextEvents;
  taskEventPagination.value = normalizeTaskEventPagination(
    payload,
    taskEvents.value.length,
  );
}

function normalizeTaskEvent(event = {}) {
  return {
    ...event,
    id:
      event.id ||
      `${event.task_type || "task"}:${event.task_id || ""}:${event.event_type || ""}:${event.created_at || ""}`,
    task_type: event.task_type || "generation",
    severity: event.severity || "info",
    message: event.message || "",
  };
}

function normalizeMonitorPayload(payload) {
  const data = payload || {};
  return {
    health: data.health || {
      level: "ok",
      label: "稳定",
      message: "暂无需要处理的后台任务",
    },
    summary: data.summary || {},
    attention_items: Array.isArray(data.attention_items)
      ? data.attention_items
      : [],
    recent_problem_events: Array.isArray(data.recent_problem_events)
      ? data.recent_problem_events
      : [],
    content_included: false,
  };
}

function normalizeTask(task = {}) {
  const summary = task.summary || {};
  const controls = task.controls || {};
  const isRevisionBatch = task.task_type === "low_score_revision_batch";
  return {
    ...task,
    task_type: task.task_type || "generation",
    is_done:
      task.is_done ?? task.is_terminal ?? terminalStatuses.has(task.status),
    controls,
    completed_chapters: isRevisionBatch
      ? Number(summary.completed_count || 0)
      : Number(summary.completed_chapters ?? task.completed_chapters ?? 0),
    total_chapters: isRevisionBatch
      ? Number(summary.total_items || 0)
      : Number(summary.total_chapters ?? task.total_chapters ?? 0),
    failed_chapters: isRevisionBatch
      ? Number(summary.failed_count || 0)
      : Number(summary.failed_chapters ?? task.failed_chapters ?? 0),
    skipped_count: Number(summary.skipped_count || 0),
    pending_count: Number(summary.pending_count || 0),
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
    failed_chapter_numbers:
      summary.failed_chapter_numbers ?? task.failed_chapter_numbers ?? [],
    recent_events: task.recent_events ?? [],
    llm_calls_performed: Number(summary.llm_calls_performed || 0),
    max_llm_calls: Number(summary.max_llm_calls || 0),
  };
}

function failedNumbers(task) {
  return Array.isArray(task.failed_chapter_numbers)
    ? task.failed_chapter_numbers
    : [];
}

function monitorMetric(key) {
  return Number(monitorSummary.value?.summary?.[key] || 0);
}

function attentionTask(item) {
  return filteredTasks.value.find(
    (task) =>
      task.task_type === item.task_type && task.task_id === item.task_id,
  );
}

function recentEvents(task) {
  return Array.isArray(task.recent_events) ? task.recent_events : [];
}

function detailFor(task) {
  return taskDetails.value[taskDetailKey(task)] || null;
}

function detailSummary(task) {
  const detail = detailFor(task);
  if (!detail) return {};
  return detail.detail?.summary || detail.detail?.event_summary || {};
}

function detailItems(task) {
  const detail = detailFor(task);
  return Array.isArray(detail?.detail?.items) ? detail.detail.items : [];
}

function generationEvents(task) {
  const detail = detailFor(task);
  return Array.isArray(detail?.detail?.events) ? detail.detail.events : [];
}

function eventTypeText(type) {
  return eventTypeLabels[type] || type || "事件";
}

function itemStatusText(status) {
  const labels = {
    pending: "待处理",
    running: "运行中",
    completed: "已完成",
    failed: "失败",
    skipped: "已跳过",
  };
  return labels[status] || status || "未知";
}

function shortTaskId(taskId = "") {
  if (!taskId || taskId.length <= 12) return taskId;
  return `${taskId.slice(0, 8)}...${taskId.slice(-4)}`;
}

function taskTypeText(taskType) {
  const labels = {
    generation: "生成",
    low_score_revision_batch: "修订批次",
  };
  return labels[taskType] || "任务";
}

function progressLabel(task) {
  return task.task_type === "low_score_revision_batch" ? "条目" : "章节";
}

function statusText(status) {
  const labels = {
    pending: "等待中",
    running: "运行中",
    paused: "已暂停",
    cancel_requested: "取消中",
    completed: "已完成",
    completed_with_issues: "带问题完成",
    failed: "失败",
    cancelled: "已取消",
  };
  return labels[status] || status || "未知";
}

function canPause(task) {
  if (task.controls && "can_pause" in task.controls)
    return Boolean(task.controls.can_pause);
  return (
    task.can_control !== false &&
    !task.is_done &&
    ["running", "pending"].includes(task.status)
  );
}

function canContinue(task) {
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

function canCancel(task) {
  if (task.controls && "can_cancel" in task.controls)
    return Boolean(task.controls.can_cancel);
  return (
    task.can_control !== false &&
    !task.is_done &&
    !terminalStatuses.has(task.status)
  );
}

function canResumeTask(task) {
  return (
    task.task_type === "low_score_revision_batch" &&
    Boolean(task.controls?.can_resume)
  );
}

function canRetryTask(task) {
  if (task.task_type === "low_score_revision_batch")
    return Boolean(task.controls?.can_retry);
  return Boolean(task.controls?.can_retry);
}

function retryActionText(task) {
  return task.task_type === "low_score_revision_batch"
    ? "重试失败项"
    : "恢复断点";
}

function checkpointForTask(taskId) {
  return filteredCheckpoints.value.find(
    (checkpoint) => checkpoint.task_id === taskId,
  );
}

function normalizeApiPath(path = "") {
  if (!path) return "";
  return path.startsWith("/api/") ? path.slice(4) : path;
}

function taskDetailKey(task) {
  return `${task.task_type || "generation"}:${task.task_id}`;
}

function detailButtonText(task) {
  if (detailLoadingTaskId.value === task.task_id) return "加载中...";
  return detailFor(task) ? "收起详情" : "查看详情";
}

function detailTaskType(task) {
  return encodeURIComponent(task.task_type || "generation");
}

function routeForAction(action, task) {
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

function bodyForAction(action, task) {
  if (task.task_type !== "low_score_revision_batch") return undefined;
  if (action === "cancel") return { confirm_cancel: true };
  if (action === "resume") return { confirm_resume: true };
  return undefined;
}

function formatTime(seconds) {
  if (!seconds) return "--";
  if (seconds < 60) return `${seconds}秒`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`;
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  return `${hours}小时${mins}分钟`;
}

function formatDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function eventSortTime(event) {
  const date = new Date(event.created_at || "");
  return Number.isNaN(date.getTime()) ? 0 : date.getTime();
}

function taskEventsRequestPath(offset = 0) {
  const params = new URLSearchParams();
  if (props.novelId) params.set("novel_id", props.novelId);
  params.set("limit", String(EVENT_PAGE_SIZE));
  params.set("offset", String(offset));
  if (eventTaskTypeFilter.value)
    params.set("task_type", eventTaskTypeFilter.value);
  if (eventSeverityFilter.value)
    params.set("severity", eventSeverityFilter.value);
  if (eventTypeFilter.value) params.set("event_type", eventTypeFilter.value);
  params.set("time_range", eventTimeRangeFilter.value || "all");
  const query = params.toString();
  return query ? `/generator/task-events?${query}` : "/generator/task-events";
}

function taskMonitorRequestPath() {
  const params = new URLSearchParams();
  if (props.novelId) params.set("novel_id", props.novelId);
  const query = params.toString();
  return query ? `/generator/task-monitor?${query}` : "/generator/task-monitor";
}

async function refreshTaskEvents() {
  eventLoading.value = true;
  try {
    const eventRes = await axios.get(taskEventsRequestPath(0));
    applyTaskEventsPayload(eventRes.data.data || {});
  } catch (error) {
    console.error("刷新任务事件失败:", error);
    showToast("刷新任务事件失败", "error");
  } finally {
    eventLoading.value = false;
  }
}

async function loadMoreTaskEvents() {
  if (!taskEventPagination.value.has_more || eventLoading.value) return;
  const nextOffset = Number(
    taskEventPagination.value.next_offset ?? taskEvents.value.length,
  );
  eventLoading.value = true;
  try {
    const eventRes = await axios.get(taskEventsRequestPath(nextOffset));
    applyTaskEventsPayload(eventRes.data.data || {}, { append: true });
  } catch (error) {
    console.error("加载更多任务事件失败:", error);
    showToast("加载更多任务事件失败", "error");
  } finally {
    eventLoading.value = false;
  }
}

async function clearEventFilters() {
  eventTimeRangeFilter.value = "all";
  eventTaskTypeFilter.value = "";
  eventSeverityFilter.value = "";
  eventTypeFilter.value = "";
  await refreshTaskEvents();
}

async function refreshTasks() {
  loading.value = true;
  try {
    const [taskRes, checkpointRes, eventRes, monitorRes] = await Promise.all([
      axios.get("/generator/task-snapshots"),
      axios.get("/generator/checkpoints"),
      axios.get(taskEventsRequestPath(0)),
      axios.get(taskMonitorRequestPath()),
    ]);
    tasks.value = normalizeTasksPayload(taskRes.data.data || []);
    checkpoints.value = checkpointRes.data.data || [];
    applyTaskEventsPayload(eventRes.data.data || {});
    monitorSummary.value = normalizeMonitorPayload(monitorRes.data.data || {});
  } catch (error) {
    console.error("刷新生成任务失败:", error);
    showToast("刷新生成任务失败", "error");
  } finally {
    loading.value = false;
  }
}

async function postTaskAction(action, task) {
  const taskId = task.task_id;
  const route = routeForAction(action, task);
  const body = bodyForAction(action, task);
  if (!route) return;
  actionTaskId.value = taskId;
  try {
    if (body) {
      await axios.post(route, body);
    } else {
      await axios.post(route);
    }
    showToast("任务状态已更新", "success");
    await refreshTasks();
    emit("task-changed");
  } catch (error) {
    console.error("更新任务状态失败:", error);
    showToast("任务操作失败", "error");
  } finally {
    actionTaskId.value = "";
  }
}

async function toggleTaskDetail(task) {
  const key = taskDetailKey(task);
  if (taskDetails.value[key]) {
    const next = { ...taskDetails.value };
    delete next[key];
    taskDetails.value = next;
    return;
  }

  detailLoadingTaskId.value = task.task_id;
  try {
    const response = await axios.get(
      `/generator/task-snapshots/${detailTaskType(task)}/${encodeURIComponent(task.task_id)}`,
    );
    taskDetails.value = {
      ...taskDetails.value,
      [key]: response.data.data || response.data,
    };
  } catch (error) {
    console.error("获取任务详情失败:", error);
    showToast("获取任务详情失败", "error");
  } finally {
    detailLoadingTaskId.value = "";
  }
}

async function resumeCheckpoint(taskId) {
  actionTaskId.value = taskId;
  try {
    await axios.post(`/generator/resume/${taskId}`);
    showToast("断点恢复已启动", "success");
    await refreshTasks();
    emit("task-changed");
  } catch (error) {
    console.error("断点恢复失败:", error);
    showToast("断点恢复失败", "error");
  } finally {
    actionTaskId.value = "";
  }
}

onMounted(() => {
  refreshTasks();
});
</script>

<style scoped>
.task-center {
  margin: 20px 0;
  padding: 22px;
}
.task-center-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.task-center-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}
.task-center-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.task-empty {
  padding: 24px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}

.task-list,
.checkpoint-list {
  display: grid;
  gap: 12px;
}

.task-monitor {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid rgba(212, 168, 67, 0.22);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}
.task-monitor.error {
  border-color: rgba(244, 67, 54, 0.34);
  background: rgba(244, 67, 54, 0.07);
}
.task-monitor.warning {
  border-color: rgba(255, 193, 7, 0.32);
  background: rgba(255, 193, 7, 0.07);
}
.task-monitor.active {
  border-color: rgba(76, 175, 80, 0.28);
  background: rgba(76, 175, 80, 0.06);
}
.monitor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.monitor-header h4 {
  margin: 0 0 4px 0;
  color: var(--gold-light);
  font-size: 14px;
}
.monitor-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 12px;
}
.monitor-health {
  padding: 3px 9px;
  border-radius: 12px;
  color: var(--paper-white);
  background: rgba(255, 255, 255, 0.12);
  font-size: 12px;
  white-space: nowrap;
}
.monitor-health.error {
  color: #ff9b9b;
  background: rgba(244, 67, 54, 0.18);
}
.monitor-health.warning {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.16);
}
.monitor-health.active {
  color: #8fe28f;
  background: rgba(76, 175, 80, 0.16);
}
.monitor-health.ok {
  color: #90caf9;
  background: rgba(33, 150, 243, 0.16);
}
.monitor-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  color: var(--ink-light);
}
.monitor-metrics div {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  min-width: 70px;
}
.monitor-metrics strong {
  color: var(--paper-white);
  font-size: 18px;
}
.monitor-metrics span {
  font-size: 12px;
}
.monitor-attention {
  display: grid;
  gap: 7px;
}
.monitor-attention-item {
  display: grid;
  grid-template-columns: auto auto minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  min-height: 32px;
  padding: 6px 8px;
  color: var(--ink-light);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
  font-size: 12px;
}
.monitor-attention-item.error {
  color: #ff9b9b;
  border-color: rgba(244, 67, 54, 0.3);
}
.monitor-attention-item.warning {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.3);
}
.monitor-attention-item small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-event-timeline {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid rgba(144, 202, 249, 0.24);
  border-radius: 6px;
  background: rgba(33, 150, 243, 0.06);
}
.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.timeline-header h4 {
  margin: 0;
  color: #90caf9;
  font-size: 14px;
}
.timeline-stats {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  color: var(--ink-light);
  font-size: 12px;
}
.timeline-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.timeline-controls select {
  min-height: 32px;
  max-width: 180px;
  padding: 6px 28px 6px 9px;
  color: var(--paper-white);
  border: 1px solid rgba(144, 202, 249, 0.24);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.22);
  font-size: 12px;
}
.timeline-list {
  display: grid;
  gap: 7px;
}
.timeline-event {
  display: grid;
  grid-template-columns: auto auto auto minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  min-height: 34px;
  padding: 6px 8px;
  color: var(--ink-light);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
  font-size: 12px;
}
.timeline-event.error {
  border-color: rgba(244, 67, 54, 0.32);
  color: #ff9b9b;
}
.timeline-event.warning {
  border-color: rgba(255, 193, 7, 0.3);
  color: #ffc107;
}
.timeline-type {
  padding: 2px 6px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.28);
  border-radius: 4px;
  background: rgba(212, 168, 67, 0.08);
  white-space: nowrap;
}
.timeline-type.low_score_revision_batch {
  color: #90caf9;
  border-color: rgba(144, 202, 249, 0.28);
  background: rgba(33, 150, 243, 0.08);
}
.timeline-event-type,
.timeline-chapter {
  white-space: nowrap;
}
.timeline-event small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.timeline-event time {
  color: rgba(224, 224, 224, 0.68);
  white-space: nowrap;
}
.timeline-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  color: var(--ink-light);
  font-size: 12px;
}
.timeline-empty {
  padding: 10px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed rgba(144, 202, 249, 0.22);
  border-radius: 6px;
  font-size: 12px;
}

.task-row,
.checkpoint-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: center;
  padding: 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.task-title-line {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.task-title {
  color: var(--paper-white);
  font-weight: 600;
}
.task-type {
  padding: 2px 7px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.28);
  border-radius: 4px;
  background: rgba(212, 168, 67, 0.08);
  font-size: 12px;
  white-space: nowrap;
}
.task-type.low_score_revision_batch {
  color: #90caf9;
  border-color: rgba(144, 202, 249, 0.28);
  background: rgba(33, 150, 243, 0.08);
}
.task-status {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  color: var(--paper-white);
  background: rgba(255, 255, 255, 0.1);
}
.task-status.running {
  background: rgba(76, 175, 80, 0.22);
  color: #8fe28f;
}
.task-status.paused {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}
.task-status.cancel_requested,
.task-status.failed,
.task-status.cancelled {
  background: rgba(244, 67, 54, 0.2);
  color: #ef5350;
}
.task-status.completed_with_issues {
  background: rgba(255, 152, 0, 0.18);
  color: #ffbd6b;
}
.task-status.completed {
  background: rgba(33, 150, 243, 0.2);
  color: #90caf9;
}
.task-status.stale {
  background: rgba(244, 67, 54, 0.22);
  color: #ff9b9b;
}
.task-status.persisted {
  background: rgba(33, 150, 243, 0.16);
  color: #90caf9;
}
.task-status.recovered {
  background: rgba(156, 39, 176, 0.18);
  color: #ce93d8;
}

.task-progress {
  position: relative;
  height: 24px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
  background: var(--bg-dark);
  margin-bottom: 10px;
}
.task-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar-dark), var(--cinnabar));
}
.task-progress span {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: white;
  text-shadow: 0 1px 2px #000;
}

.task-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: var(--ink-light);
  font-size: 13px;
}
.task-error {
  color: #ff7777;
}
.task-checkpoint {
  color: var(--gold-light);
}
.task-error-message {
  margin-top: 8px;
  color: #ff7777;
  font-size: 13px;
}
.task-recovery-hint {
  margin-top: 8px;
  padding: 7px 9px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.24);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.08);
  font-size: 13px;
  line-height: 1.5;
}
.task-diagnostics {
  margin-top: 8px;
  padding: 8px 9px;
  border: 1px solid rgba(144, 202, 249, 0.22);
  border-radius: 6px;
  background: rgba(33, 150, 243, 0.06);
}
.diagnostics-summary,
.diagnostics-events {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.diagnostics-summary {
  color: #90caf9;
  font-size: 12px;
  margin-bottom: 6px;
}
.diagnostic-event {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 100%;
  padding: 3px 7px;
  color: var(--ink-light);
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  font-size: 12px;
  background: rgba(0, 0, 0, 0.18);
}
.diagnostic-event.warning {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.35);
}
.diagnostic-event.error {
  color: #ff7777;
  border-color: rgba(244, 67, 54, 0.35);
}
.diagnostic-event small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.task-detail-panel {
  margin-top: 10px;
  padding: 10px;
  border: 1px solid rgba(212, 168, 67, 0.22);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}
.detail-summary,
.detail-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.detail-summary {
  margin-bottom: 8px;
  color: var(--gold-light);
  font-size: 12px;
}
.detail-items {
  display: grid;
}
.detail-item {
  display: grid;
  grid-template-columns: auto minmax(120px, 1fr) auto minmax(0, 1.4fr) auto;
  gap: 8px;
  align-items: center;
  padding: 6px 8px;
  color: var(--ink-light);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
  font-size: 12px;
}
.detail-item.failed,
.detail-item.error {
  border-color: rgba(244, 67, 54, 0.3);
  color: #ff9b9b;
}
.detail-item.completed {
  border-color: rgba(76, 175, 80, 0.28);
  color: #8fe28f;
}
.detail-item.warning {
  border-color: rgba(255, 193, 7, 0.3);
  color: #ffc107;
}
.detail-item small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.failed-chapters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
}
.failed-label {
  color: #ff7777;
  font-size: 12px;
}
.chapter-pill {
  padding: 3px 8px;
  border: 1px solid rgba(244, 67, 54, 0.45);
  border-radius: 12px;
  color: #ff9b9b;
  background: rgba(244, 67, 54, 0.12);
  cursor: pointer;
  font-size: 12px;
}
.chapter-pill:hover {
  background: rgba(244, 67, 54, 0.22);
}

.task-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}
.checkpoint-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}
.checkpoint-block h4 {
  margin: 0 0 12px 0;
  color: var(--gold-accent);
  font-size: 15px;
}
.checkpoint-title {
  color: var(--paper-white);
  font-weight: 600;
}
.checkpoint-meta {
  color: var(--ink-light);
  font-size: 13px;
  margin-top: 4px;
}

.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}
.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}
.btn-danger {
  border-color: #ff4444;
  color: #ff7777;
}
.btn-danger:hover:not(:disabled) {
  background: rgba(255, 68, 68, 0.1);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .task-center-header,
  .task-row,
  .checkpoint-row {
    grid-template-columns: 1fr;
  }
  .task-center-header {
    align-items: flex-start;
  }
  .monitor-header {
    display: grid;
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
  .monitor-attention-item,
  .timeline-header,
  .timeline-event {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
  .timeline-stats {
    justify-content: flex-start;
  }
  .task-actions {
    justify-content: flex-start;
  }
  .detail-item {
    grid-template-columns: 1fr;
  }
}
</style>
