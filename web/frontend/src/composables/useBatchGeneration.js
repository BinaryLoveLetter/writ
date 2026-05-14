import { ref, computed, onUnmounted } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const SCALE_PRESETS = [
  { value: "short_story", label: "20万短故事", detail: "67章·3卷" },
  { value: "novella", label: "50万中篇", detail: "125章·5卷" },
  { value: "novel", label: "80万长篇", detail: "200章·6卷" },
  { value: "long_novel", label: "100万超长篇", detail: "250章·8卷" },
  { value: "epic", label: "200万史诗", detail: "500章·10卷" },
];

const PRESET_CONFIGS = {
  short_story: { total_chapters: 67, chapter_length: 3000 },
  novella: { total_chapters: 125, chapter_length: 4000 },
  novel: { total_chapters: 200, chapter_length: 4000 },
  long_novel: { total_chapters: 250, chapter_length: 4000 },
  epic: { total_chapters: 500, chapter_length: 4000 },
};

const STATUS_LABELS = {
  pending: "待执行",
  running: "运行中",
  paused: "已暂停",
  cancelling: "取消中",
  cancelled: "已取消",
  completed: "已完成",
  completed_with_issues: "已完成(有问题)",
  failed: "已失败",
};

const ITEM_STATUS_LABELS = {
  pending: "等待",
  running: "生成中",
  paused: "已暂停",
  completed: "已完成",
  completed_with_issues: "部分完成",
  failed: "失败",
  cancelled: "已取消",
};

const TERMINAL_BATCH_STATUSES = [
  "cancelled",
  "completed",
  "completed_with_issues",
  "failed",
];

const BATCH_LIMITS = {
  max_items: 5,
  max_total_chapters: 500,
  max_estimated_tokens: 3600000,
  large_chapter_threshold: 20,
  large_token_threshold: 60000,
};

function toSafeInt(value, fallback, min = 0, max = Number.MAX_SAFE_INTEGER) {
  const parsed = Number.parseInt(value, 10);
  if (!Number.isFinite(parsed)) return fallback;
  return Math.min(max, Math.max(min, parsed));
}

function buildCostEstimate(items = []) {
  let totalChapters = 0;
  let estimatedWords = 0;

  items.forEach((item) => {
    const chapters = toSafeInt(item?.total_chapters, 10, 1, 500);
    const chapterLength = toSafeInt(item?.chapter_length, 3000, 500, 8000);
    totalChapters += chapters;
    estimatedWords += chapters * chapterLength;
  });

  const estimatedTokens = Math.round(estimatedWords * 1.8);
  const estimatedWritingCalls = totalChapters;
  const estimatedMonitoringCalls = items.length;
  const warnings = [];
  const hardViolations = [];

  if (items.length > BATCH_LIMITS.max_items) {
    hardViolations.push(`作品数 ${items.length} 超过上限 ${BATCH_LIMITS.max_items}`);
  }
  if (totalChapters > BATCH_LIMITS.max_total_chapters) {
    hardViolations.push(`预计章节数 ${totalChapters} 超过上限 ${BATCH_LIMITS.max_total_chapters}`);
  }
  if (estimatedTokens > BATCH_LIMITS.max_estimated_tokens) {
    hardViolations.push(`估算 token ${estimatedTokens} 超过上限 ${BATCH_LIMITS.max_estimated_tokens}`);
  }

  const largeReasons = [];
  if (totalChapters > BATCH_LIMITS.large_chapter_threshold) {
    largeReasons.push(`预计章节数超过 ${BATCH_LIMITS.large_chapter_threshold}`);
  }
  if (estimatedTokens > BATCH_LIMITS.large_token_threshold) {
    largeReasons.push(`估算 token 超过 ${BATCH_LIMITS.large_token_threshold}`);
  }
  if (largeReasons.length > 0) {
    warnings.push(`批次规模较大，创建前需要显式确认: ${largeReasons.join("；")}`);
  }
  warnings.push(...hardViolations);

  return {
    item_count: items.length,
    total_chapters: totalChapters,
    estimated_words: estimatedWords,
    estimated_tokens: estimatedTokens,
    estimated_writing_calls: estimatedWritingCalls,
    estimated_monitoring_calls: estimatedMonitoringCalls,
    estimated_total_calls: estimatedWritingCalls + estimatedMonitoringCalls,
    requires_confirmation: largeReasons.length > 0,
    limit_exceeded: hardViolations.length > 0,
    warnings,
    limits: { ...BATCH_LIMITS },
  };
}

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
      currentBatch.value.cost_estimate || currentBatch.value.metadata?.cost_estimate;
    if (storedEstimate?.estimated_total_calls) {
      return storedEstimate.estimated_total_calls;
    }
    const items = batchItems.value.length || currentBatch.value.total_items || 0;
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

  async function fetchBatches(options = {}) {
    try {
      loading.value = true;
      const params = {};
      if (options.status) params.status = options.status;
      if (options.limit) params.limit = options.limit;
      const r =
        Object.keys(params).length > 0
          ? await axios.get("/generator/batches", { params })
          : await axios.get("/generator/batches");
      if (r.data?.data) {
        batches.value = r.data.data;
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
      if (r.data?.data) {
        const data = r.data.data;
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
      const r = await axios.post("/generator/batches/estimate", {
        name: "",
        concurrency: 1,
        items,
      });
      if (r.data?.data?.cost_estimate) {
        batchCreateEstimate.value = r.data.data.cost_estimate;
      }
    } catch (err) {
      console.error("获取批次估算失败，使用本地估算:", err);
    }
    return batchCreateEstimate.value;
  }

  async function createBatch(name, items, options = {}) {
    try {
      loading.value = true;
      const r = await axios.post("/generator/batches", {
        name,
        concurrency: 1,
        items,
        confirm_large_batch: Boolean(options.confirmLargeBatch),
      });
      if (r.data?.data) {
        const data = r.data.data;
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

  async function startBatch(batchId) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/start`);
      if (r.data?.data) {
        currentBatch.value = r.data.data;
        showToast("批次已启动", "success");
        startPolling(batchId);
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "启动失败";
      showToast(detail, "error");
      return null;
    }
  }

  async function pauseBatch(batchId) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/pause`);
      if (r.data?.data) {
        currentBatch.value = r.data.data;
        showToast("批次已暂停", "info");
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "暂停失败";
      showToast(detail, "error");
      return null;
    }
  }

  async function resumeBatch(batchId) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/resume`);
      if (r.data?.data) {
        currentBatch.value = r.data.data;
        showToast("批次已恢复", "success");
        startPolling(batchId);
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "恢复失败";
      showToast(detail, "error");
      return null;
    }
  }

  async function cancelBatch(batchId) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/cancel`);
      if (r.data?.data) {
        currentBatch.value = r.data.data;
        showToast("批次已取消", "warning");
        stopPolling();
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "取消失败";
      showToast(detail, "error");
      return null;
    }
  }

  async function retryFailed(batchId) {
    try {
      const r = await axios.post(`/generator/batches/${batchId}/retry-failed`);
      if (r.data?.data) {
        currentBatch.value = r.data.data;
        showToast("正在重试失败作品", "info");
        startPolling(batchId);
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "重试失败";
      showToast(detail, "error");
      return null;
    }
  }

  async function fetchEvents(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/events`, {
        params: { limit: 50 },
      });
      if (r.data?.data) {
        batchEvents.value = r.data.data;
      }
    } catch (err) {
      console.error("获取批次事件失败:", err);
    }
  }

  async function fetchReadinessSummary(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/readiness-summary`);
      if (r.data?.data) {
        readinessSummary.value = r.data.data;
      }
    } catch (err) {
      console.error("获取发布就绪汇总失败:", err);
    }
  }

  async function fetchDiagnostics(batchId) {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/diagnostics`);
      if (r.data?.data) {
        batchDiagnostics.value = r.data.data;
      }
      return batchDiagnostics.value;
    } catch (err) {
      console.error("获取批次诊断失败:", err);
      return null;
    }
  }

  async function fetchExportSummary(batchId, format = "txt") {
    try {
      const r = await axios.get(`/generator/batches/${batchId}/export-summary`, {
        params: { format },
      });
      if (r.data?.data) {
        batchExportSummary.value = r.data.data;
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
      if (r.data?.data) {
        batchCostReport.value = r.data.data;
      }
      return batchCostReport.value;
    } catch (err) {
      console.error("获取批次成本报告失败:", err);
      return null;
    }
  }

  async function deleteBatch(batchId) {
    try {
      const r = await axios.delete(`/generator/batches/${batchId}`);
      if (r.data?.data?.deleted) {
        batches.value = batches.value.filter((batch) => batch.batch_id !== batchId);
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
      const r = await axios.post("/generator/batches/cleanup", {
        keep_latest_terminal: keepLatestTerminal,
      });
      if (r.data?.data) {
        showToast(`已清理 ${r.data.data.deleted_count || 0} 个历史批次`, "success");
        await fetchBatches();
        return r.data.data;
      }
    } catch (err) {
      const detail = err.response?.data?.detail || "清理历史批次失败";
      showToast(detail, "error");
    }
    return null;
  }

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
      if (currentBatch.value && doneStatuses.includes(currentBatch.value.status)) {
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
