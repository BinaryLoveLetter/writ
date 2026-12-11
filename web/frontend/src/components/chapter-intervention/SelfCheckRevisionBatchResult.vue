<template>
  <div
    v-if="revisionBatchResult"
    class="queue-result revision-batch"
    data-testid="self-check-revision-batch-result"
  >
    <strong>批量修订结果</strong>
    <span>
      {{ executionStatusText(revisionBatchResult.status) }} ·
      {{ revisionBatchResult.summary?.completed_count || 0 }} 完成 /
      {{ revisionBatchResult.summary?.failed_count || 0 }} 失败 /
      {{ revisionBatchResult.summary?.pending_count || 0 }} 待执行 ·
      {{ revisionBatchResult.summary?.llm_calls_performed || 0 }} LLM
    </span>
    <SelfCheckRevisionBatchControls
      :batch-control-loading="batchControlLoading"
      :can-cancel-revision-batch="canCancelRevisionBatch"
      :can-resume-revision-batch="canResumeRevisionBatch"
      :can-retry-revision-batch="canRetryRevisionBatch"
      @cancel-batch="$emit('cancel-batch')"
      @resume-batch="$emit('resume-batch')"
      @retry-batch="$emit('retry-batch')"
    />
    <SelfCheckRevisionBatchItems
      :batch-rollback-results="batchRollbackResults"
      :results="revisionBatchResult.results"
      :rollback-loading="rollbackLoading"
      @rollback-batch-item="$emit('rollback-batch-item', $event)"
    />
    <RevisionDiffViewer :items="batchItems" />
    <button
      type="button"
      class="btn-gothic btn-small"
      data-testid="revision-history-toggle"
      @click="historyOpen = !historyOpen"
    >
      {{ historyOpen ? "收起修订历史" : "查看修订历史" }}
    </button>
    <RevisionHistoryDrawer
      :open="historyOpen"
      :batch="revisionBatchResult"
      :items="batchItems"
      :loading="rollbackLoading"
      @close="historyOpen = false"
      @undo-item="$emit('undo-batch-item', $event)"
      @undo-batch="$emit('undo-batch')"
    />
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { executionStatusText } from "../../utils/chapterInterventionView";
import { normalizeRevisionBatchItems } from "../../utils/revisionBatchView";
import RevisionDiffViewer from "../revision-batch/RevisionDiffViewer.vue";
import RevisionHistoryDrawer from "../revision-batch/RevisionHistoryDrawer.vue";
import SelfCheckRevisionBatchControls from "./SelfCheckRevisionBatchControls.vue";
import SelfCheckRevisionBatchItems from "./SelfCheckRevisionBatchItems.vue";

const props = defineProps({
  revisionBatchResult: { type: Object, default: null },
  canCancelRevisionBatch: { type: Boolean, default: false },
  canRetryRevisionBatch: { type: Boolean, default: false },
  canResumeRevisionBatch: { type: Boolean, default: false },
  batchControlLoading: { type: Boolean, default: false },
  batchRollbackResults: { type: Object, required: true },
  rollbackLoading: { type: Boolean, default: false },
});

defineEmits([
  "cancel-batch",
  "retry-batch",
  "resume-batch",
  "rollback-batch-item",
  "undo-batch-item",
  "undo-batch",
]);

const historyOpen = ref(false);
const batchItems = computed(() =>
  normalizeRevisionBatchItems(
    props.revisionBatchResult?.items ||
      props.revisionBatchResult?.results ||
      [],
  ),
);
</script>

<style scoped>
.queue-result {
  display: grid;
  gap: 5px;
  padding: 8px 10px;
  border: 1px solid rgba(76, 175, 80, 0.45);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(76, 175, 80, 0.12);
  font-size: 12px;
}

.queue-result span {
  color: var(--ink-light);
}
</style>
