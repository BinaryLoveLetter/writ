<template>
  <div v-if="plan" class="self-check-plan" data-testid="self-check-plan">
    <SelfCheckPlanHeader :plan="plan" :summary="summary" />
    <SelfCheckPlanActions
      :actions="plan.actions"
      :queue-loading="queueLoading"
      @load-queue="$emit('load-queue', $event)"
    />
    <SelfCheckQueuePanel
      :queue-preview="queuePreview"
      :queue-estimated-llm-calls="queueEstimatedLlmCalls"
      :can-execute-queue="canExecuteQueue"
      :execute-loading="executeLoading"
      :execution-result="executionResult"
      :can-create-revision-draft="canCreateRevisionDraft"
      :draft-loading="draftLoading"
      :can-execute-revision-batch="canExecuteRevisionBatch"
      :batch-loading="batchLoading"
      :revision-draft="revisionDraft"
      :revision-draft-preview="revisionDraftPreview"
      :can-apply-revision-draft="canApplyRevisionDraft"
      :apply-loading="applyLoading"
      :revision-apply-result="revisionApplyResult"
      :revision-apply-status-text="revisionApplyStatusText"
      :can-rollback-revision="canRollbackRevision"
      :rollback-loading="rollbackLoading"
      :rollback-result="rollbackResult"
      :revision-batch-result="revisionBatchResult"
      :can-cancel-revision-batch="canCancelRevisionBatch"
      :can-retry-revision-batch="canRetryRevisionBatch"
      :can-resume-revision-batch="canResumeRevisionBatch"
      :batch-control-loading="batchControlLoading"
      :batch-rollback-results="batchRollbackResults"
      @open-queue-item="$emit('open-queue-item', $event)"
      @execute-queue="$emit('execute-queue')"
      @create-draft="$emit('create-draft')"
      @execute-batch="$emit('execute-batch')"
      @apply-draft="$emit('apply-draft')"
      @rollback-revision="$emit('rollback-revision')"
      @cancel-batch="$emit('cancel-batch')"
      @retry-batch="$emit('retry-batch')"
      @resume-batch="$emit('resume-batch')"
      @rollback-batch-item="$emit('rollback-batch-item', $event)"
      @undo-batch-item="$emit('undo-batch-item', $event)"
      @undo-batch="$emit('undo-batch')"
    />
    <SelfCheckPlanItems
      :items="items"
      @open-chapter="$emit('open-chapter', $event)"
    />
  </div>
</template>

<script setup>
import SelfCheckPlanActions from "./SelfCheckPlanActions.vue";
import SelfCheckPlanHeader from "./SelfCheckPlanHeader.vue";
import SelfCheckPlanItems from "./SelfCheckPlanItems.vue";
import SelfCheckQueuePanel from "./SelfCheckQueuePanel.vue";

defineProps({
  plan: { type: Object, default: null },
  summary: { type: Object, required: true },
  items: { type: Array, required: true },
  queuePreview: { type: Object, default: null },
  queueEstimatedLlmCalls: { type: Number, default: 0 },
  queueLoading: { type: Boolean, default: false },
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
  "load-queue",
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
  "open-chapter",
]);
</script>

<style scoped>
.self-check-plan {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}
</style>
