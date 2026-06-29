import axios from "../utils/axios";
import {
  batchCleanupMessage,
  batchCleanupPayload,
  batchDeleteSucceeded,
  batchResponseData,
} from "../utils/batchGenerationView";
import { showToast } from "../utils/toast";

export function useBatchGenerationActions({
  batches,
  currentBatch,
  fetchBatches,
  startPolling,
  stopPolling,
}) {
  async function runBatchAction(
    batchId,
    action,
    { fallback, toast, type, poll },
  ) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/${action}`);
      const data = batchResponseData(r.data);
      if (data) {
        currentBatch.value = data;
        showToast(toast, type);
        if (poll) startPolling(batchId);
        return data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || fallback;
      showToast(detail, "error");
    }
    return null;
  }

  async function startBatch(batchId) {
    return runBatchAction(batchId, "start", {
      fallback: "启动失败",
      poll: true,
      toast: "批次已启动",
      type: "success",
    });
  }

  async function pauseBatch(batchId) {
    return runBatchAction(batchId, "pause", {
      fallback: "暂停失败",
      toast: "批次已暂停",
      type: "info",
    });
  }

  async function resumeBatch(batchId) {
    return runBatchAction(batchId, "resume", {
      fallback: "恢复失败",
      poll: true,
      toast: "批次已恢复",
      type: "success",
    });
  }

  async function cancelBatch(batchId) {
    const data = await runBatchAction(batchId, "cancel", {
      fallback: "取消失败",
      toast: "批次已取消",
      type: "warning",
    });
    if (data) stopPolling();
    return data;
  }

  async function retryFailed(batchId) {
    return runBatchAction(batchId, "retry-failed", {
      fallback: "重试失败",
      poll: true,
      toast: "正在重试失败作品",
      type: "info",
    });
  }

  async function deleteBatch(batchId) {
    try {
      const r = await axios.delete(`/generator/batches/${batchId}`);
      if (batchDeleteSucceeded(r.data)) {
        batches.value = batches.value.filter(
          (batch) => batch.batch_id !== batchId,
        );
        showToast("批次已删除", "success");
        return true;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "删除批次失败";
      showToast(detail, "error");
    }
    return false;
  }

  async function cleanupBatches(keepLatestTerminal = 20) {
    try {
      const r = await axios.post(
        "/generator/batches/cleanup",
        batchCleanupPayload(keepLatestTerminal),
      );
      const data = batchResponseData(r.data);
      if (data) {
        showToast(batchCleanupMessage(data), "success");
        await fetchBatches();
        return data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "清理历史批次失败";
      showToast(detail, "error");
    }
    return null;
  }

  return {
    cancelBatch,
    cleanupBatches,
    deleteBatch,
    pauseBatch,
    resumeBatch,
    retryFailed,
    startBatch,
  };
}
