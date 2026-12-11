<template>
  <div
    v-if="queuePreview"
    class="self-check-queue"
    data-testid="self-check-queue"
  >
    <SelfCheckQueuePreview
      :can-execute-queue="canExecuteQueue"
      :execute-loading="executeLoading"
      :queue-estimated-llm-calls="queueEstimatedLlmCalls"
      :queue-preview="queuePreview"
      @execute-queue="$emit('execute-queue')"
      @open-queue-item="$emit('open-queue-item', $event)"
    />
    <SelfCheckQueueExecutionResult :execution-result="executionResult" />
    <button
      v-if="canCreateRevisionDraft"
      type="button"
      class="btn-gothic btn-small btn-primary"
      data-testid="self-check-revision-draft"
      :disabled="draftLoading"
      @click="$emit('create-draft')"
    >
      {{ draftLoading ? "生成中..." : "生成修订草稿" }}
    </button>
    <button
      v-if="canExecuteRevisionBatch"
      type="button"
      class="btn-gothic btn-small btn-primary"
      data-testid="self-check-revision-batch"
      :disabled="batchLoading"
      @click="$emit('execute-batch')"
    >
      {{ batchLoading ? "批量修订中..." : "批量修订低分章节" }}
    </button>
    <SelfCheckRevisionResults
      :apply-loading="applyLoading"
      :batch-control-loading="batchControlLoading"
      :batch-rollback-results="batchRollbackResults"
      :can-apply-revision-draft="canApplyRevisionDraft"
      :can-cancel-revision-batch="canCancelRevisionBatch"
      :can-resume-revision-batch="canResumeRevisionBatch"
      :can-retry-revision-batch="canRetryRevisionBatch"
      :can-rollback-revision="canRollbackRevision"
      :revision-apply-result="revisionApplyResult"
      :revision-apply-status-text="revisionApplyStatusText"
      :revision-batch-result="revisionBatchResult"
      :revision-draft="revisionDraft"
      :revision-draft-preview="revisionDraftPreview"
      :rollback-loading="rollbackLoading"
      :rollback-result="rollbackResult"
      @apply-draft="$emit('apply-draft')"
      @cancel-batch="$emit('cancel-batch')"
      @resume-batch="$emit('resume-batch')"
      @retry-batch="$emit('retry-batch')"
      @rollback-batch-item="$emit('rollback-batch-item', $event)"
      @undo-batch-item="$emit('undo-batch-item', $event)"
      @undo-batch="$emit('undo-batch')"
      @rollback-revision="$emit('rollback-revision')"
    />
    <button
      v-if="queuePreview.summary?.first_chapter_number"
      type="button"
      class="btn-gothic btn-small"
      data-testid="self-check-queue-open-first"
      @click="$emit('open-queue-item', queuePreview.items[0])"
    >
      打开首个待处理章节
    </button>
  </div>
</template>

<script setup>
import SelfCheckQueueExecutionResult from "./SelfCheckQueueExecutionResult.vue";
import SelfCheckQueuePreview from "./SelfCheckQueuePreview.vue";
import SelfCheckRevisionResults from "./SelfCheckRevisionResults.vue";

defineProps({
  queuePreview: { type: Object, default: null },
  queueEstimatedLlmCalls: { type: Number, default: 0 },
  canExecuteQueue: { type: Boolean, default: false },
  executeLoading: { type: Boolean, default: false },
  executionResult: { type: Object, default: null },
  canCreateRevisionDraft: { type: Boolean, default: false },
  draftLoading: { type: Boolean, default: false },
  canExecuteRevisionBatch: { type: Boolean, default: false },
  batchLoading: { type: Boolean, default: false },
  revisionDraft: { type: Object, default: null },
  revisionDraftPreview: { type: String, default: "" },
  canApplyRevisionDraft: { type: Boolean, default: false },
  applyLoading: { type: Boolean, default: false },
  revisionApplyResult: { type: Object, default: null },
  revisionApplyStatusText: { type: String, default: "" },
  canRollbackRevision: { type: Boolean, default: false },
  rollbackLoading: { type: Boolean, default: false },
  rollbackResult: { type: Object, default: null },
  revisionBatchResult: { type: Object, default: null },
  canCancelRevisionBatch: { type: Boolean, default: false },
  canRetryRevisionBatch: { type: Boolean, default: false },
  canResumeRevisionBatch: { type: Boolean, default: false },
  batchControlLoading: { type: Boolean, default: false },
  batchRollbackResults: { type: Object, required: true },
});

defineEmits([
  "open-queue-item",
  "execute-queue",
  "create-draft",
  "execute-batch",
  "apply-draft",
  "rollback-revision",
  "cancel-batch",
  "retry-batch",
  "resume-batch",
  "rollback-batch-item",
  "undo-batch-item",
  "undo-batch",
]);
</script>

<style scoped>
.self-check-queue {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}
</style>
