<template>
  <div class="queue-result-actions">
    <button
      v-if="canCancelRevisionBatch"
      type="button"
      class="btn-gothic btn-small"
      data-testid="self-check-revision-batch-cancel"
      :disabled="batchControlLoading"
      @click="$emit('cancel-batch')"
    >
      {{ batchControlLoading ? "处理中..." : "取消任务" }}
    </button>
    <button
      v-if="canRetryRevisionBatch"
      type="button"
      class="btn-gothic btn-small btn-primary"
      data-testid="self-check-revision-batch-retry"
      :disabled="batchControlLoading"
      @click="$emit('retry-batch')"
    >
      {{ batchControlLoading ? "处理中..." : "重试失败项" }}
    </button>
    <button
      v-if="canResumeRevisionBatch"
      type="button"
      class="btn-gothic btn-small btn-primary"
      data-testid="self-check-revision-batch-resume"
      :disabled="batchControlLoading"
      @click="$emit('resume-batch')"
    >
      {{ batchControlLoading ? "处理中..." : "恢复任务" }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  canCancelRevisionBatch: { type: Boolean, default: false },
  canRetryRevisionBatch: { type: Boolean, default: false },
  canResumeRevisionBatch: { type: Boolean, default: false },
  batchControlLoading: { type: Boolean, default: false },
});

defineEmits(["cancel-batch", "retry-batch", "resume-batch"]);
</script>

<style scoped>
.queue-result-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
</style>
