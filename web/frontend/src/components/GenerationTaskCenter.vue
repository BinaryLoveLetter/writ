<template>
  <TaskCenterShell
    :action-task-id="actionTaskId"
    :checkpoint-for-task="checkpointForTask"
    :detail-for="detailFor"
    :detail-loading-task-id="detailLoadingTaskId"
    :event-filters="eventFilters"
    :event-loading="eventLoading"
    :event-type-options="eventTypeOptions"
    :filtered-checkpoints="filteredCheckpoints"
    :filtered-tasks="filteredTasks"
    :has-event-filters="hasEventFilters"
    :hidden-finished-task-count="hiddenFinishedTaskCount"
    :show-finished-tasks="showFinishedTasks"
    :loading="loading"
    :monitor-attention-rows="monitorAttentionRows"
    :monitor-health="monitorHealth"
    :monitor-metrics="monitorMetrics"
    :monitor-summary="monitorSummary"
    :orphan-checkpoints="orphanCheckpoints"
    :show-task-timeline="showTaskTimeline"
    :task-event-pagination="taskEventPagination"
    :task-events="taskEvents"
    :timeline-summary="timelineSummary"
    :visible-task-events="visibleTaskEvents"
    @clear-event-filters="clearEventFilters"
    @load-more-task-events="loadMoreTaskEvents"
    @open-chapter-number="$emit('open-chapter-number', $event)"
    @post-task-action="postTaskAction"
    @refresh-tasks="refreshTasks"
    @resume-checkpoint="resumeCheckpoint"
    @toggle-finished-tasks="toggleFinishedTasks"
    @toggle-task-detail="toggleTaskDetail"
    @update-event-filter="updateEventFilter"
  />
</template>

<script setup>
import TaskCenterShell from "./task-center/TaskCenterShell.vue";
import { useGenerationTaskCenter } from "../composables/useGenerationTaskCenter";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const emit = defineEmits(["open-chapter-number", "task-changed"]);

const {
  actionTaskId,
  checkpointForTask,
  clearEventFilters,
  detailFor,
  detailLoadingTaskId,
  eventFilters,
  eventLoading,
  eventTypeOptions,
  filteredCheckpoints,
  filteredTasks,
  hasEventFilters,
  hiddenFinishedTaskCount,
  showFinishedTasks,
  toggleFinishedTasks,
  loadMoreTaskEvents,
  loading,
  monitorAttentionRows,
  monitorHealth,
  monitorMetrics,
  monitorSummary,
  orphanCheckpoints,
  postTaskAction,
  refreshTasks,
  resumeCheckpoint,
  showTaskTimeline,
  taskEventPagination,
  taskEvents,
  timelineSummary,
  toggleTaskDetail,
  updateEventFilter,
  visibleTaskEvents,
} = useGenerationTaskCenter(props, emit);
</script>
