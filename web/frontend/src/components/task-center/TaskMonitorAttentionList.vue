<template>
  <div class="monitor-attention">
    <div
      v-for="row in rows"
      :key="row.item.id || `${row.item.task_type}-${row.item.task_id}`"
      class="monitor-attention-item"
      :class="row.item.severity"
    >
      <span>{{ taskTypeText(row.item.task_type) }}</span>
      <span>{{ statusText(row.item.status) }}</span>
      <strong v-if="row.item.next_action_summary" class="attention-action">
        {{ row.item.next_action_summary.label }}
      </strong>
      <small>{{
        row.item.next_action_summary?.message || row.item.reasons.join(" / ")
      }}</small>
      <button
        v-if="row.task"
        class="btn-gothic btn-small"
        type="button"
        @click="$emit('open-task-detail', row.task)"
      >
        查看
      </button>
    </div>
  </div>
</template>

<script setup>
import { statusText, taskTypeText } from "../../utils/taskCenter";

defineProps({
  rows: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["open-task-detail"]);
</script>

<style scoped>
.monitor-attention {
  display: grid;
  gap: 7px;
}
.monitor-attention-item {
  display: grid;
  grid-template-columns: auto auto auto minmax(0, 1fr) auto;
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
.monitor-attention-item.success {
  color: #8fe28f;
  border-color: rgba(76, 175, 80, 0.28);
}
.monitor-attention-item.active {
  color: #90caf9;
  border-color: rgba(33, 150, 243, 0.28);
}
.monitor-attention-item.info {
  color: var(--ink-light);
}
.attention-action {
  color: inherit;
  font-size: 12px;
  white-space: nowrap;
}
.monitor-attention-item small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 760px) {
  .monitor-attention-item {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
