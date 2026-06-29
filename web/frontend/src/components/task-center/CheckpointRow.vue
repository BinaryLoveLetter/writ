<template>
  <div class="checkpoint-row">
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
      :disabled="actionLoading"
      aria-label="恢复断点"
      @click="$emit('resume', checkpoint.task_id)"
    >
      恢复
    </button>
  </div>
</template>

<script setup>
import { formatDateTime, shortTaskId } from "../../utils/taskCenter";

defineProps({
  checkpoint: {
    type: Object,
    required: true,
  },
  actionLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["resume"]);
</script>

<style scoped>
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
.checkpoint-title {
  color: var(--paper-white);
  font-weight: 600;
}
.checkpoint-meta {
  color: var(--ink-light);
  font-size: 13px;
  margin-top: 4px;
}

@media (max-width: 760px) {
  .checkpoint-row {
    grid-template-columns: 1fr;
  }
}
</style>
