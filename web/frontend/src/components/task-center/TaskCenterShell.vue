<template>
  <section class="task-center gothic-card" aria-label="生成任务中心">
    <TaskCenterHeader
      :loading="loading"
      @refresh-tasks="$emit('refresh-tasks')"
    />

    <div
      v-if="hiddenFinishedTaskCount > 0 || showFinishedTasks"
      class="task-history-toolbar"
    >
      <span>
        {{
          showFinishedTasks
            ? "正在显示全部任务历史"
            : `已隐藏 ${hiddenFinishedTaskCount} 条已结束且无需处理的任务`
        }}
      </span>
      <button
        type="button"
        class="btn-gothic btn-small"
        data-testid="toggle-finished-tasks"
        @click="$emit('toggle-finished-tasks')"
      >
        {{ showFinishedTasks ? "隐藏历史" : "显示历史" }}
      </button>
    </div>

    <TaskCenterStatusMessage
      v-if="loading && filteredTasks.length === 0"
      message="正在加载任务..."
    />

    <TaskCenterStatusMessage
      v-else-if="
        filteredTasks.length === 0 &&
        filteredCheckpoints.length === 0 &&
        !showTaskTimeline &&
        !monitorSummary
      "
      message="当前小说暂无后台任务或可恢复断点。"
    />

    <TaskMonitorSummary
      v-if="monitorSummary"
      :monitor-health="monitorHealth"
      :metrics="monitorMetrics"
      :attention-rows="monitorAttentionRows"
      @open-task-detail="$emit('toggle-task-detail', $event)"
    />

    <TaskEventTimeline
      v-if="showTaskTimeline"
      :timeline-summary="timelineSummary"
      :filters="eventFilters"
      :event-type-options="eventTypeOptions"
      :has-event-filters="hasEventFilters"
      :visible-task-events="visibleTaskEvents"
      :task-event-pagination="taskEventPagination"
      :task-event-count="taskEvents.length"
      :event-loading="eventLoading"
      @update-filter="
        (field, value) => $emit('update-event-filter', field, value)
      "
      @clear-filters="$emit('clear-event-filters')"
      @load-more="$emit('load-more-task-events')"
    />

    <TaskListBlock
      v-if="filteredTasks.length > 0"
      :tasks="filteredTasks"
      :detail-for="detailFor"
      :checkpoint-for-task="checkpointForTask"
      :action-task-id="actionTaskId"
      :detail-loading-task-id="detailLoadingTaskId"
      @open-chapter-number="$emit('open-chapter-number', $event)"
      @toggle-task-detail="$emit('toggle-task-detail', $event)"
      @post-task-action="
        (action, actionTask) => $emit('post-task-action', action, actionTask)
      "
      @resume-checkpoint="$emit('resume-checkpoint', $event)"
    />

    <TaskCheckpointBlock
      v-if="orphanCheckpoints.length > 0"
      :checkpoints="orphanCheckpoints"
      :action-task-id="actionTaskId"
      @resume="$emit('resume-checkpoint', $event)"
    />
  </section>
</template>

<script setup>
import TaskCenterHeader from "./TaskCenterHeader.vue";
import TaskCheckpointBlock from "./TaskCheckpointBlock.vue";
import TaskEventTimeline from "./TaskEventTimeline.vue";
import TaskListBlock from "./TaskListBlock.vue";
import TaskCenterStatusMessage from "./TaskCenterStatusMessage.vue";
import TaskMonitorSummary from "./TaskMonitorSummary.vue";

defineProps({
  actionTaskId: {
    type: String,
    default: "",
  },
  checkpointForTask: {
    type: Function,
    required: true,
  },
  detailFor: {
    type: Function,
    required: true,
  },
  detailLoadingTaskId: {
    type: String,
    default: "",
  },
  eventFilters: {
    type: Object,
    required: true,
  },
  eventLoading: {
    type: Boolean,
    default: false,
  },
  eventTypeOptions: {
    type: Array,
    default: () => [],
  },
  filteredCheckpoints: {
    type: Array,
    default: () => [],
  },
  filteredTasks: {
    type: Array,
    default: () => [],
  },
  hasEventFilters: {
    type: Boolean,
    default: false,
  },
  hiddenFinishedTaskCount: {
    type: Number,
    default: 0,
  },
  showFinishedTasks: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  monitorAttentionRows: {
    type: Array,
    default: () => [],
  },
  monitorHealth: {
    type: Object,
    default: null,
  },
  monitorMetrics: {
    type: Object,
    default: null,
  },
  monitorSummary: {
    type: Object,
    default: null,
  },
  orphanCheckpoints: {
    type: Array,
    default: () => [],
  },
  showTaskTimeline: {
    type: Boolean,
    default: false,
  },
  taskEventPagination: {
    type: Object,
    required: true,
  },
  taskEvents: {
    type: Array,
    default: () => [],
  },
  timelineSummary: {
    type: Object,
    required: true,
  },
  visibleTaskEvents: {
    type: Array,
    default: () => [],
  },
});

defineEmits([
  "clear-event-filters",
  "load-more-task-events",
  "open-chapter-number",
  "post-task-action",
  "refresh-tasks",
  "resume-checkpoint",
  "toggle-finished-tasks",
  "toggle-task-detail",
  "update-event-filter",
]);
</script>

<style scoped>
.task-history-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin: -4px 0 12px;
  padding: 8px 10px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  color: var(--ink-light);
  font-size: 12px;
}

.task-center {
  margin: 20px 0;
  padding: 22px;
}
</style>
