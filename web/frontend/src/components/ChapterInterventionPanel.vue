<template>
  <section
    class="chapter-interventions gothic-card"
    data-testid="chapter-intervention-panel"
    aria-label="章节人工干预"
  >
    <InterventionPanelHeader :loading="loading" @refresh="loadInterventions" />

    <InterventionStatusMessage
      v-if="loading && chapters.length === 0 && !selfCheckPlan"
      message="正在加载章节干预建议..."
    />
    <InterventionStatusMessage
      v-else-if="chapters.length === 0 && !selfCheckPlan"
      message="暂无章节，生成或新建章节后可查看干预建议。"
    />

    <template v-else>
      <InterventionSummary :visible="chapters.length > 0" :summary="summary" />

      <SelfCheckPlan
        :plan="selfCheckPlan"
        :summary="selfCheckSummary"
        :items="selfCheckItems"
        :queue-preview="queuePreview"
        :queue-estimated-llm-calls="queueEstimatedLlmCalls"
        :queue-loading="queueLoading"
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
        @load-queue="loadSelfCheckQueue"
        @open-queue-item="openQueueItem"
        @execute-queue="executeSelfCheckQueue"
        @create-draft="createRevisionDraft"
        @execute-batch="executeRevisionBatch"
        @apply-draft="applyRevisionDraft"
        @rollback-revision="rollbackRevision"
        @cancel-batch="cancelRevisionBatch"
        @retry-batch="retryRevisionBatch"
        @resume-batch="resumeRevisionBatch"
        @rollback-batch-item="rollbackBatchRevision"
        @undo-batch-item="undoRevisionBatchItem"
        @undo-batch="undoRevisionBatch"
        @open-chapter="$emit('open-chapter', $event)"
      />

      <InterventionChapterList
        :chapters="visibleChapters"
        @open-chapter="$emit('open-chapter', $event)"
        @run-checklist="$emit('run-checklist', $event)"
        @run-quality-check="$emit('run-quality-check', $event)"
      />
    </template>
  </section>
</template>

<script setup>
import { toRef } from "vue";
import InterventionChapterList from "./chapter-intervention/InterventionChapterList.vue";
import InterventionPanelHeader from "./chapter-intervention/InterventionPanelHeader.vue";
import InterventionStatusMessage from "./chapter-intervention/InterventionStatusMessage.vue";
import InterventionSummary from "./chapter-intervention/InterventionSummary.vue";
import SelfCheckPlan from "./chapter-intervention/SelfCheckPlan.vue";
import { useChapterInterventions } from "../composables/useChapterInterventions";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const emit = defineEmits([
  "open-chapter",
  "run-checklist",
  "run-quality-check",
]);

const {
  loading,
  queueLoading,
  executeLoading,
  draftLoading,
  applyLoading,
  rollbackLoading,
  batchLoading,
  batchControlLoading,
  summary,
  chapters,
  selfCheckPlan,
  queuePreview,
  executionResult,
  revisionDraft,
  revisionApplyResult,
  rollbackResult,
  revisionBatchResult,
  batchRollbackResults,
  visibleChapters,
  selfCheckSummary,
  selfCheckItems,
  canExecuteQueue,
  canCreateRevisionDraft,
  canExecuteRevisionBatch,
  canApplyRevisionDraft,
  canRollbackRevision,
  revisionDraftPreview,
  revisionApplyStatusText,
  queueEstimatedLlmCalls,
  canCancelRevisionBatch,
  canRetryRevisionBatch,
  canResumeRevisionBatch,
  openQueueItem,
  loadSelfCheckQueue,
  createRevisionDraft,
  applyRevisionDraft,
  rollbackRevision,
  executeRevisionBatch,
  cancelRevisionBatch,
  retryRevisionBatch,
  resumeRevisionBatch,
  rollbackBatchRevision,
  undoRevisionBatchItem,
  undoRevisionBatch,
  executeSelfCheckQueue,
  loadInterventions,
} = useChapterInterventions(toRef(props, "novelId"), emit);
</script>

<style scoped>
.chapter-interventions {
  margin: 20px 0;
  padding: 22px;
}
</style>
