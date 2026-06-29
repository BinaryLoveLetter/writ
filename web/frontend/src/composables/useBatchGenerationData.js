/* eslint-disable no-console -- 批量生成后台刷新失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import {
  batchCreatePayload,
  batchEstimatePayload,
  batchEventsParams,
  batchExportSummaryParams,
  batchListParams,
  batchListResponseData,
  batchResponseData,
  buildCostEstimate,
  TERMINAL_BATCH_STATUSES,
} from "../utils/batchGenerationView";

export function useBatchGenerationData({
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
}) {
  async function fetchBatches(options = {}) {
    try {
      loading.value = true;
      const params = batchListParams(options);
      const r =
        Object.keys(params).length > 0
          ? await axios.get("/generator/batches", { params })
          : await axios.get("/generator/batches");
      const data = batchListResponseData(r.data, null);
      if (data) {
        batches.value = data;
      }
    } catch (err) {
      console.error("获取批次列表失败:", err);
    } finally {
      loading.value = false;
    }
  }

  async function fetchBatch(batchId) {
    try {
      loading.value = true;
      const r = await axios.get(`/generator/batches/${batchId}`);
      const data = batchResponseData(r.data);
      if (data) {
        currentBatch.value = data;
        batchItems.value = data.items || [];
        batchEvents.value = data.events || [];
        if (!TERMINAL_BATCH_STATUSES.includes(data.status)) {
          batchDiagnostics.value = null;
          batchExportSummary.value = null;
          batchCostReport.value = null;
        }
      }
    } catch (err) {
      console.error("获取批次详情失败:", err);
    } finally {
      loading.value = false;
    }
  }

  async function estimateBatch(items) {
    const localEstimate = buildCostEstimate(items);
    batchCreateEstimate.value = localEstimate;
    try {
      const r = await axios.post(
        "/generator/batches/estimate",
        batchEstimatePayload(items),
      );
      const data = batchResponseData(r.data);
      if (data?.cost_estimate) {
        batchCreateEstimate.value = data.cost_estimate;
      }
    } catch (err) {
      console.error("获取批次估算失败，使用本地估算:", err);
    }
    return batchCreateEstimate.value;
  }

  async function createBatch(name, items, options = {}) {
    try {
      loading.value = true;
      const r = await axios.post(
        "/generator/batches",
        batchCreatePayload(name, items, options),
      );
      const data = batchResponseData(r.data);
      if (data) {
        currentBatch.value = data;
        batchItems.value = data.items || [];
        batchEvents.value = data.events || [];
        showToast("批次创建成功", "success");
        await fetchBatches();
        return data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "创建批次失败";
      if (typeof detail === "object") {
        if (detail.cost_estimate) {
          batchCreateEstimate.value = detail.cost_estimate;
        }
        showToast(detail.message || "创建批次失败", "error");
      } else {
        showToast(detail, "error");
      }
      return null;
    } finally {
      loading.value = false;
    }
  }

  async function fetchEvents(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/events`, {
        params: batchEventsParams(),
      });
      const data = batchListResponseData(r.data, null);
      if (data) {
        batchEvents.value = data;
      }
    } catch (err) {
      console.error("获取批次事件失败:", err);
    }
  }

  async function fetchReadinessSummary(batchId) {
    try {
      const r = await axios.get(
        `/generator/batches/${batchId}/readiness-summary`,
      );
      const data = batchResponseData(r.data);
      if (data) {
        readinessSummary.value = data;
      }
    } catch (err) {
      console.error("获取发布就绪汇总失败:", err);
    }
  }

  async function fetchDiagnostics(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/diagnostics`);
      const data = batchResponseData(r.data);
      if (data) {
        batchDiagnostics.value = data;
      }
      return batchDiagnostics.value;
    } catch (err) {
      console.error("获取批次诊断失败:", err);
      return null;
    }
  }

  async function fetchExportSummary(batchId, format = "txt") {
    try {
      const r = await axios.get(
        `/generator/batches/${batchId}/export-summary`,
        {
          params: batchExportSummaryParams(format),
        },
      );
      const data = batchResponseData(r.data);
      if (data) {
        batchExportSummary.value = data;
      }
      return batchExportSummary.value;
    } catch (err) {
      console.error("获取批次导出摘要失败:", err);
      return null;
    }
  }

  async function fetchCostReport(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/cost-report`);
      const data = batchResponseData(r.data);
      if (data) {
        batchCostReport.value = data;
      }
      return batchCostReport.value;
    } catch (err) {
      console.error("获取批次成本报告失败:", err);
      return null;
    }
  }

  return {
    createBatch,
    estimateBatch,
    fetchBatch,
    fetchBatches,
    fetchCostReport,
    fetchDiagnostics,
    fetchEvents,
    fetchExportSummary,
    fetchReadinessSummary,
  };
}
