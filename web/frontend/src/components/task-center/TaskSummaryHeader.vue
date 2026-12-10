<template>
  <div class="task-summary-header">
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

    <TaskSummaryProgressBar :task="task" />
    <TaskSummaryMeta :task="task" />
  </div>
</template>

<script setup>
import { shortTaskId, statusText, taskTypeText } from "../../utils/taskCenter";
import TaskSummaryMeta from "./TaskSummaryMeta.vue";
import TaskSummaryProgressBar from "./TaskSummaryProgressBar.vue";

defineProps({
  task: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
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

.task-type.batch_generation {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.32);
  background: rgba(255, 193, 7, 0.08);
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
</style>
