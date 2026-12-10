import { computed, onMounted, onUnmounted, ref } from "vue";
import { useBatchGeneration } from "./useBatchGeneration";
import { useBatchGenerationPanelActions } from "./useBatchGenerationPanelActions";
import axios from "../utils/axios";
import {
  actionableBatchDiagnostics,
  availableNovelsFromResponse,
  batchItemConfigWithPreset,
  batchItemConfigWithValue,
  canSubmitBatchCreate,
  nextSelectedNovelState,
  selectedBatchItems as buildSelectedBatchItems,
} from "../utils/batchGenerationView";

export function useBatchGenerationPanel() {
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
    PRESET_CONFIGS,
    STATUS_LABELS,
    ITEM_STATUS_LABELS,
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
    startPolling,
    stopPolling,
    fetchReadinessSummary,
    fetchDiagnostics,
    fetchExportSummary,
    fetchCostReport,
    deleteBatch,
    cleanupBatches,
  } = useBatchGeneration();

  const showCreateForm = ref(false);
  const newBatchName = ref("");
  const availableNovels = ref([]);
  const selectedNovelIds = ref([]);
  const itemConfigs = ref({});
  const confirmLargeBatch = ref(false);
  const batchStatusFilter = ref("");

  const selectedBatchItems = computed(() => {
    return buildSelectedBatchItems(selectedNovelIds.value, itemConfigs.value);
  });

  const canSubmitCreateBatch = computed(() => {
    return canSubmitBatchCreate({
      selectedNovelCount: selectedNovelIds.value.length,
      loading: loading.value,
      createGuardrailExceeded: createGuardrailExceeded.value,
      needsLargeBatchConfirmation: needsLargeBatchConfirmation.value,
      confirmLargeBatch: confirmLargeBatch.value,
    });
  });

  const actionableDiagnostics = computed(() => {
    return actionableBatchDiagnostics(batchDiagnostics.value);
  });

  async function loadBatches() {
    await fetchBatches({ status: batchStatusFilter.value || undefined });
  }

  async function loadBatch(batchId) {
    await fetchBatch(batchId);
    await fetchReadinessSummary(batchId);
    await fetchExportSummary(batchId);
    await fetchCostReport(batchId);
    await fetchDiagnostics(batchId);
    if (
      currentBatch.value &&
      ["running", "paused"].includes(currentBatch.value.status)
    ) {
      startPolling(batchId);
    }
  }

  function clearBatchDetail() {
    currentBatch.value = null;
    batchDiagnostics.value = null;
    batchExportSummary.value = null;
    batchCostReport.value = null;
  }

  function goBackToList() {
    stopPolling();
    clearBatchDetail();
    loadBatches();
  }

  async function loadNovels() {
    try {
      const response = await axios.get("/novels/");
      const novels = availableNovelsFromResponse(response.data, null);
      if (novels) {
        availableNovels.value = novels;
      }
    } catch {
      // 列表加载失败时保留空数组，批次列表本身仍可使用。
    }
  }

  function toggleNovelSelection(novelId) {
    const nextState = nextSelectedNovelState({
      selectedNovelIds: selectedNovelIds.value,
      itemConfigs: itemConfigs.value,
      novelId,
    });
    selectedNovelIds.value = nextState.selectedNovelIds;
    itemConfigs.value = nextState.itemConfigs;
    refreshLocalEstimate();
  }

  function applyPreset(novelId, scale) {
    const preset = PRESET_CONFIGS[scale];
    if (preset) {
      itemConfigs.value = batchItemConfigWithPreset(
        itemConfigs.value,
        novelId,
        scale,
        preset,
      );
      refreshLocalEstimate();
    }
  }

  function setConfig(novelId, key, value) {
    itemConfigs.value = batchItemConfigWithValue(
      itemConfigs.value,
      novelId,
      key,
      value,
    );
    refreshLocalEstimate();
  }

  function refreshLocalEstimate() {
    batchCreateEstimate.value = buildCostEstimate(selectedBatchItems.value);
    if (!batchCreateEstimate.value.requires_confirmation) {
      confirmLargeBatch.value = false;
    }
  }

  async function submitCreateBatch() {
    const items = selectedBatchItems.value;
    const latestEstimate = await estimateBatch(items);
    if (latestEstimate?.limit_exceeded) {
      return;
    }
    if (latestEstimate?.requires_confirmation && !confirmLargeBatch.value) {
      return;
    }
    const batch = await createBatch(newBatchName.value || "批次", items, {
      confirmLargeBatch: confirmLargeBatch.value,
    });
    if (batch) {
      showCreateForm.value = false;
      newBatchName.value = "";
      selectedNovelIds.value = [];
      itemConfigs.value = {};
      confirmLargeBatch.value = false;
      refreshLocalEstimate();
    }
  }

  const {
    handleCancel,
    handleCleanup,
    handleDeleteBatch,
    handleDiagnosticAction,
    handlePause,
    handleReadinessAction,
    handleResume,
    handleRetry,
    handleStart,
    openApiTarget,
    openNovelTarget,
  } = useBatchGenerationPanelActions({
    batchCostReport,
    batchDiagnostics,
    batchExportSummary,
    batchStatusFilter,
    cancelBatch,
    cleanupBatches,
    clearBatchDetail,
    currentBatch,
    deleteBatch,
    loadBatch,
    loadBatches,
    pauseBatch,
    resumeBatch,
    retryFailed,
    startBatch,
  });

  onMounted(async () => {
    await loadNovels();
    await loadBatches();
  });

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
  };
}
