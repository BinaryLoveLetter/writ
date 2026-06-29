<template>
  <div class="task-meta">
    <span
      >{{ progressLabel(task) }} {{ task.completed_chapters || 0 }}/{{
        task.total_chapters || 0
      }}</span
    >
    <span v-if="task.failed_chapters > 0" class="task-error"
      >失败 {{ task.failed_chapters }}</span
    >
    <span v-if="task.skipped_count > 0">跳过 {{ task.skipped_count }}</span>
    <span v-if="task.pending_count > 0">待处理 {{ task.pending_count }}</span>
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
</template>

<script setup>
import { formatTime, progressLabel } from "../../utils/taskCenter";

defineProps({
  task: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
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
</style>
