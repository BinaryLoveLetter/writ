<template>
  <SelfCheckRevisionDraftResult
    :apply-loading="applyLoading"
    :can-apply-revision-draft="canApplyRevisionDraft"
    :revision-draft="revisionDraft"
    :revision-draft-preview="revisionDraftPreview"
    @apply-draft="$emit('apply-draft')"
  />
  <SelfCheckRevisionApplyResult
    :can-rollback-revision="canRollbackRevision"
    :revision-apply-result="revisionApplyResult"
    :revision-apply-status-text="revisionApplyStatusText"
    :rollback-loading="rollbackLoading"
    @rollback-revision="$emit('rollback-revision')"
  />
  <SelfCheckRevisionRollbackResult :rollback-result="rollbackResult" />
  <SelfCheckRevisionBatchResult
    :batch-control-loading="batchControlLoading"
    :batch-rollback-results="batchRollbackResults"
    :can-cancel-revision-batch="canCancelRevisionBatch"
    :can-resume-revision-batch="canResumeRevisionBatch"
    :can-retry-revision-batch="canRetryRevisionBatch"
    :revision-batch-result="revisionBatchResult"
    :rollback-loading="rollbackLoading"
    @cancel-batch="$emit('cancel-batch')"
    @resume-batch="$emit('resume-batch')"
    @retry-batch="$emit('retry-batch')"
    @rollback-batch-item="$emit('rollback-batch-item', $event)"
    @undo-batch-item="$emit('undo-batch-item', $event)"
    @undo-batch="$emit('undo-batch')"
  />
</template>

<script setup>
import SelfCheckRevisionApplyResult from "./SelfCheckRevisionApplyResult.vue";
import SelfCheckRevisionBatchResult from "./SelfCheckRevisionBatchResult.vue";
import SelfCheckRevisionDraftResult from "./SelfCheckRevisionDraftResult.vue";
import SelfCheckRevisionRollbackResult from "./SelfCheckRevisionRollbackResult.vue";

defineProps({
  applyLoading: { type: Boolean, default: false },
  batchControlLoading: { type: Boolean, default: false },
  batchRollbackResults: { type: Object, required: true },
  canApplyRevisionDraft: { type: Boolean, default: false },
  canCancelRevisionBatch: { type: Boolean, default: false },
  canResumeRevisionBatch: { type: Boolean, default: false },
  canRetryRevisionBatch: { type: Boolean, default: false },
  canRollbackRevision: { type: Boolean, default: false },
  revisionApplyResult: { type: Object, default: null },
  revisionApplyStatusText: { type: String, default: "" },
  revisionBatchResult: { type: Object, default: null },
  revisionDraft: { type: Object, default: null },
  revisionDraftPreview: { type: String, default: "" },
  rollbackLoading: { type: Boolean, default: false },
  rollbackResult: { type: Object, default: null },
});

defineEmits([
  "apply-draft",
  "cancel-batch",
  "resume-batch",
  "retry-batch",
  "rollback-batch-item",
  "undo-batch-item",
  "undo-batch",
  "rollback-revision",
]);
</script>
