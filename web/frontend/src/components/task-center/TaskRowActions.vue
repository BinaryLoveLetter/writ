<template>
  <div class="task-actions">
    <button
      class="btn-gothic btn-small"
      :disabled="detailLoading"
      aria-label="查看任务详情"
      @click="$emit('toggle-detail', task)"
    >
      {{ detailButtonText }}
    </button>
    <button
      v-if="canPause(task)"
      class="btn-gothic btn-small"
      :disabled="actionLoading"
      aria-label="暂停任务"
      @click="$emit('task-action', 'pause', task)"
    >
      暂停
    </button>
    <button
      v-if="canContinue(task)"
      class="btn-gothic btn-small btn-primary"
      :disabled="actionLoading"
      aria-label="继续任务"
      @click="$emit('task-action', 'continue', task)"
    >
      继续
    </button>
    <button
      v-if="canCancel(task)"
      class="btn-gothic btn-small btn-danger"
      :disabled="actionLoading"
      aria-label="取消任务"
      @click="$emit('task-action', 'cancel', task)"
    >
      取消
    </button>
    <button
      v-if="canResumeTask(task)"
      class="btn-gothic btn-small btn-primary"
      :disabled="actionLoading"
      aria-label="恢复任务"
      @click="$emit('task-action', 'resume', task)"
    >
      恢复任务
    </button>
    <button
      v-if="canRetryTask(task)"
      class="btn-gothic btn-small"
      :disabled="actionLoading"
      :aria-label="retryActionText(task)"
      @click="$emit('task-action', 'retry', task)"
    >
      {{ retryActionText(task) }}
    </button>
    <button
      v-else-if="checkpoint"
      class="btn-gothic btn-small"
      :disabled="actionLoading"
      aria-label="恢复断点"
      @click="$emit('resume-checkpoint', task.task_id)"
    >
      恢复断点
    </button>
  </div>
</template>

<script setup>
import { computed } from "vue";
import {
  canCancel,
  canContinue,
  canPause,
  canResumeTask,
  canRetryTask,
  retryActionText,
} from "../../utils/taskCenter";

const props = defineProps({
  task: {
    type: Object,
    required: true,
  },
  checkpoint: {
    type: Object,
    default: null,
  },
  actionLoading: {
    type: Boolean,
    default: false,
  },
  detail: {
    type: Object,
    default: null,
  },
  detailLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["toggle-detail", "task-action", "resume-checkpoint"]);

const detailButtonText = computed(() => {
  if (props.detailLoading) return "加载中...";
  return props.detail ? "收起详情" : "查看详情";
});
</script>

<style scoped>
.task-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 760px) {
  .task-actions {
    justify-content: flex-start;
  }
}
</style>
