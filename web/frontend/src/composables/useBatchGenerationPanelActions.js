import axios from "../utils/axios";
import {
  diagnosticNovelTarget,
  readinessActionTargets,
  stripApiPrefix,
} from "../utils/batchGenerationView";

export function useBatchGenerationPanelActions({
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
}) {
  async function handleStart() {
    if (currentBatch.value) {
      await startBatch(currentBatch.value.batch_id);
    }
  }

  async function handlePause() {
    if (currentBatch.value) {
      await pauseBatch(currentBatch.value.batch_id);
    }
  }

  async function handleResume() {
    if (currentBatch.value) {
      await resumeBatch(currentBatch.value.batch_id);
    }
  }

  async function handleCancel() {
    if (currentBatch.value) {
      await cancelBatch(currentBatch.value.batch_id);
    }
  }

  async function handleRetry() {
    if (currentBatch.value) {
      await retryFailed(currentBatch.value.batch_id);
      batchDiagnostics.value = null;
      batchExportSummary.value = null;
      batchCostReport.value = null;
    }
  }

  async function handleCleanup() {
    await cleanupBatches(20);
    if (batchStatusFilter.value) {
      await loadBatches();
    }
  }

  async function handleDeleteBatch(batchId) {
    const deleted = await deleteBatch(batchId);
    if (deleted && currentBatch.value?.batch_id === batchId) {
      clearBatchDetail();
    }
    await loadBatches();
  }

  async function handleDiagnosticAction(action) {
    if (action.code === "retry_failed_item") {
      await handleRetry();
      return;
    }
    if (action.code === "resume_checkpoint" && action.target) {
      await axios.post(stripApiPrefix(action.target));
      if (currentBatch.value) {
        await loadBatch(currentBatch.value.batch_id);
      }
      return;
    }
    if (action.code === "inspect_publish_readiness" && action.target) {
      window.open(diagnosticNovelTarget(action), "_blank");
    }
  }

  function openApiTarget(target) {
    if (!target) return;
    window.open(target, "_blank");
  }

  function openNovelTarget(novelId) {
    if (!novelId) return;
    window.open(`/novels/${novelId}`, "_blank");
  }

  function handleReadinessAction(action) {
    if (action.action === "retry_failed" && currentBatch.value) {
      handleRetry();
      return;
    }

    const targets = readinessActionTargets(action);
    for (const target of targets.apiTargets) {
      openApiTarget(target);
    }
    for (const novelId of targets.novelTargets) {
      openNovelTarget(novelId);
    }
  }

  return {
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
  };
}
