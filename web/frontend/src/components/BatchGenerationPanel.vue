<template>
  <section
    class="batch-generation-panel gothic-card"
    data-testid="batch-generation-panel"
    aria-label="批量生成面板"
  >
    <div class="batch-header">
      <div>
        <h3 class="cinnabar-text">批量生成</h3>
        <p>创建批次，一次生成多本小说</p>
      </div>
      <div class="batch-header-actions">
        <button
          v-if="currentBatch"
          class="btn-gothic btn-small"
          data-testid="batch-back-to-list"
          @click="goBackToList"
        >
          返回列表
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="loading"
          data-testid="batch-refresh"
          @click="
            currentBatch ? loadBatch(currentBatch.batch_id) : loadBatches()
          "
        >
          {{ loading ? "加载中..." : "刷新" }}
        </button>
      </div>
    </div>

    <BatchListView
      v-if="!currentBatch"
      v-model:batch-status-filter="batchStatusFilter"
      v-model:show-create-form="showCreateForm"
      v-model:new-batch-name="newBatchName"
      v-model:confirm-large-batch="confirmLargeBatch"
      :batches="batches"
      :loading="loading"
      :available-novels="availableNovels"
      :selected-novel-ids="selectedNovelIds"
      :item-configs="itemConfigs"
      :scale-presets="SCALE_PRESETS"
      :status-labels="STATUS_LABELS"
      :batch-create-estimate="batchCreateEstimate"
      :needs-large-batch-confirmation="needsLargeBatchConfirmation"
      :create-guardrail-exceeded="createGuardrailExceeded"
      :can-submit-create-batch="canSubmitCreateBatch"
      @load-batches="loadBatches"
      @cleanup="handleCleanup"
      @load-batch="loadBatch"
      @delete-batch="handleDeleteBatch"
      @toggle-novel-selection="toggleNovelSelection"
      @apply-preset="applyPreset"
      @set-config="setConfig"
      @cancel-create="showCreateForm = false"
      @submit-create="submitCreateBatch"
    />

    <BatchDetailView
      v-else
      :batch="currentBatch"
      :overview="batchOverview"
      :estimated-call-count="estimatedCallCount"
      :batch-status="batchStatus"
      :status-labels="STATUS_LABELS"
      :can-start="canStart"
      :can-pause="canPause"
      :can-cancel="canCancel"
      :can-retry="canRetry"
      :items="batchItems"
      :available-novels="availableNovels"
      :item-status-labels="ITEM_STATUS_LABELS"
      :events="batchEvents"
      :readiness-summary="readinessSummary"
      :export-summary="batchExportSummary"
      :cost-report="batchCostReport"
      :diagnostics="batchDiagnostics"
      :actionable-diagnostics="actionableDiagnostics"
      @start="handleStart"
      @pause="handlePause"
      @resume="handleResume"
      @cancel="handleCancel"
      @retry="handleRetry"
      @readiness-action="handleReadinessAction"
      @open-export="openApiTarget"
      @open-novel="openNovelTarget"
      @diagnostic-action="handleDiagnosticAction"
    />
  </section>
</template>

<script setup>
import BatchDetailView from "./batch-generation/BatchDetailView.vue";
import BatchListView from "./batch-generation/BatchListView.vue";
import { useBatchGenerationPanel } from "../composables/useBatchGenerationPanel";

const {
  batches,
  currentBatch,
  batchItems,
  batchEvents,
  readinessSummary,
  batchDiagnostics,
  batchExportSummary,
  batchCostReport,
  batchCreateEstimate,
  loading,
  batchStatus,
  batchOverview,
  estimatedCallCount,
  needsLargeBatchConfirmation,
  createGuardrailExceeded,
  canStart,
  canPause,
  canCancel,
  canRetry,
  SCALE_PRESETS,
  STATUS_LABELS,
  ITEM_STATUS_LABELS,
  showCreateForm,
  newBatchName,
  availableNovels,
  selectedNovelIds,
  itemConfigs,
  confirmLargeBatch,
  batchStatusFilter,
  canSubmitCreateBatch,
  actionableDiagnostics,
  loadBatches,
  loadBatch,
  goBackToList,
  toggleNovelSelection,
  applyPreset,
  setConfig,
  submitCreateBatch,
  handleStart,
  handlePause,
  handleResume,
  handleCancel,
  handleRetry,
  handleCleanup,
  handleDeleteBatch,
  handleDiagnosticAction,
  openApiTarget,
  openNovelTarget,
  handleReadinessAction,
} = useBatchGenerationPanel();
</script>

<style scoped>
.batch-generation-panel {
  padding: 1.25rem;
}

.batch-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
}

.batch-header h3 {
  margin: 0 0 0.25rem;
}

.batch-header p {
  margin: 0;
  color: var(--color-muted, #888);
  font-size: 0.85rem;
}

.batch-header-actions {
  display: flex;
  gap: 0.5rem;
}
</style>
