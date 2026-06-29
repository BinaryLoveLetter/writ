<template>
  <div class="batch-detail-view" data-testid="batch-detail">
    <BatchDetailSummary
      :batch="batch"
      :overview="overview"
      :estimated-call-count="estimatedCallCount"
      :batch-status="batchStatus"
      :status-labels="statusLabels"
      :can-start="canStart"
      :can-pause="canPause"
      :can-cancel="canCancel"
      :can-retry="canRetry"
      @start="$emit('start')"
      @pause="$emit('pause')"
      @resume="$emit('resume')"
      @cancel="$emit('cancel')"
      @retry="$emit('retry')"
    />

    <BatchItemList
      :items="items"
      :available-novels="availableNovels"
      :item-status-labels="itemStatusLabels"
    />

    <BatchEventLog :events="events" />

    <BatchReadinessSummary
      :summary="readinessSummary"
      @action="$emit('readiness-action', $event)"
    />

    <BatchExportSummary
      :summary="exportSummary"
      :available-novels="availableNovels"
      @open-export="$emit('open-export', $event)"
      @open-novel="$emit('open-novel', $event)"
    />

    <BatchCostReport :report="costReport" />

    <BatchDiagnostics
      :diagnostics="diagnostics"
      :actionable-items="actionableDiagnostics"
      :available-novels="availableNovels"
      @action="$emit('diagnostic-action', $event)"
    />
  </div>
</template>

<script setup>
import BatchCostReport from "./BatchCostReport.vue";
import BatchDetailSummary from "./BatchDetailSummary.vue";
import BatchDiagnostics from "./BatchDiagnostics.vue";
import BatchEventLog from "./BatchEventLog.vue";
import BatchExportSummary from "./BatchExportSummary.vue";
import BatchItemList from "./BatchItemList.vue";
import BatchReadinessSummary from "./BatchReadinessSummary.vue";

defineProps({
  actionableDiagnostics: {
    type: Array,
    default: () => [],
  },
  availableNovels: {
    type: Array,
    default: () => [],
  },
  batch: {
    type: Object,
    required: true,
  },
  batchStatus: {
    type: String,
    default: "",
  },
  canCancel: {
    type: Boolean,
    default: false,
  },
  canPause: {
    type: Boolean,
    default: false,
  },
  canRetry: {
    type: Boolean,
    default: false,
  },
  canStart: {
    type: Boolean,
    default: false,
  },
  costReport: {
    type: Object,
    default: null,
  },
  diagnostics: {
    type: Object,
    default: null,
  },
  estimatedCallCount: {
    type: Number,
    default: 0,
  },
  events: {
    type: Array,
    default: () => [],
  },
  exportSummary: {
    type: Object,
    default: null,
  },
  itemStatusLabels: {
    type: Object,
    required: true,
  },
  items: {
    type: Array,
    default: () => [],
  },
  overview: {
    type: Object,
    default: null,
  },
  readinessSummary: {
    type: Object,
    default: null,
  },
  statusLabels: {
    type: Object,
    required: true,
  },
});

defineEmits([
  "cancel",
  "diagnostic-action",
  "open-export",
  "open-novel",
  "pause",
  "readiness-action",
  "resume",
  "retry",
  "start",
]);
</script>

<style scoped>
.batch-detail-view {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
</style>
