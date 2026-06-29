import { ref, computed, onUnmounted } from "vue";
import { useBatchGenerationActions } from "./useBatchGenerationActions";
import { useBatchGenerationData } from "./useBatchGenerationData";
import {
  BATCH_LIMITS,
  buildCostEstimate,
  ITEM_STATUS_LABELS,
  PRESET_CONFIGS,
  SCALE_PRESETS,
  STATUS_LABELS,
  TERMINAL_BATCH_STATUSES,
} from "../utils/batchGenerationView";

export function useBatchGeneration() {
  const batches = ref([]);
  const currentBatch = ref(null);
  const batchItems = ref([]);
  const batchEvents = ref([]);
  const readinessSummary = ref(null);
  const batchDiagnostics = ref(null);
  const batchExportSummary = ref(null);
  const batchCostReport = ref(null);
  const batchCreateEstimate = ref(buildCostEstimate([]));
  const loading = ref(false);
  const pollingTimer = ref(null);
  const pollingBatchId = ref(null);

  const batchStatus = computed(() => {
    if (!currentBatch.value) return "pending";
    return currentBatch.value.status;
  });

  const batchOverview = computed(() => {
    if (!currentBatch.value) return null;
    const b = currentBatch.value;
    return {
      total: b.total_items || batchItems.value.length,
      running: b.running_items || 0,
      completed: b.completed_items || 0,
      failed: b.failed_items || 0,
      paused: batchItems.value.filter((i) => i.status === "paused").length,
      pending: batchItems.value.filter((i) => i.status === "pending").length,
    };
  });

  const estimatedCallCount = computed(() => {
    if (!currentBatch.value) return 0;
    const storedEstimate =
      currentBatch.value.cost_estimate ||
      currentBatch.value.metadata?.cost_estimate;
    if (storedEstimate?.estimated_total_calls) {
      return storedEstimate.estimated_total_calls;
    }
    const items =
      batchItems.value.length || currentBatch.value.total_items || 0;
    let total = 0;
    batchItems.value.forEach((item) => {
      const cfg = item.config || {};
      total += cfg.total_chapters || 10;
    });
    return total || items * 10;
  });

  const canStart = computed(() => {
    return batchStatus.value === "pending";
  });

  const canPause = computed(() => {
    return batchStatus.value === "running";
  });

  const canCancel = computed(() => {
    return (
      !TERMINAL_BATCH_STATUSES.includes(batchStatus.value) &&
      batchStatus.value !== "cancelling"
    );
  });

  const canRetry = computed(() => {
    return batchItems.value.some((i) => i.status === "failed");
  });

  const needsLargeBatchConfirmation = computed(() => {
    return Boolean(batchCreateEstimate.value?.requires_confirmation);
  });

  const createGuardrailExceeded = computed(() => {
    return Boolean(batchCreateEstimate.value?.limit_exceeded);
  });

  const {
    createBatch,
    estimateBatch,
    fetchBatch,
    fetchBatches,
    fetchCostReport,
    fetchDiagnostics,
    fetchEvents,
    fetchExportSummary,
    fetchReadinessSummary,
  } = useBatchGenerationData({
    batchCostReport,
    batchCreateEstimate,
    batchDiagnostics,
    batchEvents,
    batchExportSummary,
    batchItems,
    batches,
    currentBatch,
    loading,
    readinessSummary,
  });

  const {
    cancelBatch,
    cleanupBatches,
    deleteBatch,
    pauseBatch,
    resumeBatch,
    retryFailed,
    startBatch,
  } = useBatchGenerationActions({
    batches,
    currentBatch,
    fetchBatches,
    startPolling,
    stopPolling,
  });

  function startPolling(batchId) {
    stopPolling();
    pollingBatchId.value = batchId;
    pollingTimer.value = setInterval(async () => {
      await fetchBatch(batchId);
      await fetchEvents(batchId);
      const doneStatuses = [
        "completed",
        "completed_with_issues",
        "failed",
        "cancelled",
      ];
      if (
        currentBatch.value &&
        doneStatuses.includes(currentBatch.value.status)
      ) {
        await fetchReadinessSummary(batchId);
        await fetchExportSummary(batchId);
        await fetchCostReport(batchId);
        await fetchDiagnostics(batchId);
        stopPolling();
      }
    }, 3000);
  }

  function stopPolling() {
    if (pollingTimer.value) {
      clearInterval(pollingTimer.value);
      pollingTimer.value = null;
    }
    pollingBatchId.value = null;
  }

  onUnmounted(() => {
    stopPolling();
  });

  return {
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
    PRESET_CONFIGS,
    STATUS_LABELS,
    ITEM_STATUS_LABELS,
    BATCH_LIMITS,
    buildCostEstimate,
    fetchBatches,
    fetchBatch,
    estimateBatch,
    createBatch,
    startBatch,
    pauseBatch,
    resumeBatch,
    cancelBatch,
    retryFailed,
    fetchEvents,
    fetchReadinessSummary,
    fetchDiagnostics,
    fetchExportSummary,
    fetchCostReport,
    deleteBatch,
    cleanupBatches,
    startPolling,
    stopPolling,
  };
}
