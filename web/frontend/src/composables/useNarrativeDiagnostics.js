import { computed, onMounted, ref, unref, watch } from "vue";
import axios from "../utils/axios";
import { fetchNarrativeDiagnostics } from "../utils/narrativeDiagnosticsApi";
import { downloadNarrativeExport } from "../utils/narrativeDiagnosticsExport";
import {
  assignDiagnosticsState,
  blockerItems as getBlockerItems,
  drillValidationMessage as getDrillValidationMessage,
  goNoGoTitle as getGoNoGoTitle,
  hasDiagnosticContent,
  prefixedErrorMessage,
  readinessLabel as getReadinessLabel,
  resetDiagnosticsStateRefs,
  shadowPromptRatio as getShadowPromptRatio,
  warningItems as getWarningItems,
} from "../utils/narrativeDiagnosticsView";

export function useNarrativeDiagnostics(novelId) {
  const loading = ref(false);
  const loaded = ref(false);
  const drillRunning = ref(false);
  const shadowPromptRunning = ref(false);
  const snapshotSaving = ref(false);
  const exportingSnapshot = ref(false);
  const shadowPromptExporting = ref(false);
  const errorMessage = ref("");
  const drillErrorMessage = ref("");
  const snapshotMessage = ref("");
  const shadowPromptMessage = ref("");
  const diagnostics = ref({});
  const readiness = ref({});
  const trend = ref({});
  const promptPreview = ref({});
  const goNoGoSnapshot = ref({});
  const snapshots = ref([]);
  const shadowPromptLatest = ref(null);
  const shadowPromptTrend = ref({});
  const drillResult = ref(null);
  const drillStartChapter = ref(1);
  const drillEndChapter = ref(3);
  const drillEvidenceLimit = ref(8);
  const diagnosticsStateRefs = {
    diagnostics,
    drillErrorMessage,
    drillResult,
    goNoGoSnapshot,
    loaded,
    promptPreview,
    readiness,
    shadowPromptLatest,
    shadowPromptMessage,
    shadowPromptTrend,
    snapshotMessage,
    snapshots,
    trend,
  };

  const readinessLabel = computed(() => getReadinessLabel(readiness.value));
  const blockerItems = computed(() =>
    getBlockerItems(readiness.value, promptPreview.value),
  );
  const warningItems = computed(() =>
    getWarningItems(readiness.value, trend.value, promptPreview.value),
  );
  const hasContent = computed(() =>
    hasDiagnosticContent({
      diagnostics: diagnostics.value,
      readiness: readiness.value,
      trend: trend.value,
      promptPreview: promptPreview.value,
    }),
  );
  const hasLlmCalls = computed(() => promptPreview.value.llm_calls);
  const goNoGoItems = computed(() => goNoGoSnapshot.value.checklist || []);
  const goNoGoReady = computed(() => goNoGoSnapshot.value.ready === true);
  const goNoGoTitle = computed(() => getGoNoGoTitle(goNoGoReady.value));
  const latestSnapshot = computed(() => snapshots.value[0] || null);
  const shadowPromptChecklist = computed(
    () => shadowPromptLatest.value?.checklist || [],
  );
  const shadowPromptRatio = computed(() =>
    getShadowPromptRatio(shadowPromptLatest.value, shadowPromptTrend.value),
  );
  const drillValidationMessage = computed(() => {
    return getDrillValidationMessage(
      drillStartChapter.value,
      drillEndChapter.value,
      drillEvidenceLimit.value,
    );
  });
  const canRunDrill = computed(
    () => !drillValidationMessage.value && Boolean(unref(novelId)),
  );

  async function loadDiagnostics() {
    const currentNovelId = unref(novelId);
    if (!currentNovelId) return;
    loading.value = true;
    errorMessage.value = "";
    try {
      const normalized = await fetchNarrativeDiagnostics(currentNovelId);
      assignDiagnosticsState(diagnosticsStateRefs, normalized);
    } catch (error) {
      errorMessage.value = prefixedErrorMessage("加载叙事诊断失败", error);
    } finally {
      loading.value = false;
    }
  }

  async function saveGoNoGoSnapshot() {
    const currentNovelId = unref(novelId);
    if (!currentNovelId || snapshotSaving.value) return;
    snapshotSaving.value = true;
    snapshotMessage.value = "";
    try {
      const { data } = await axios.post(
        `/novels/${currentNovelId}/narrative-go-no-go`,
        null,
        { silent: true },
      );
      goNoGoSnapshot.value = data?.data || {};
      snapshotMessage.value = `已保存 ${goNoGoSnapshot.value.decision || "snapshot"}`;
      await loadDiagnostics();
    } catch (error) {
      snapshotMessage.value = prefixedErrorMessage("保存失败", error);
    } finally {
      snapshotSaving.value = false;
    }
  }

  async function runShadowPromptAudit() {
    const currentNovelId = unref(novelId);
    if (!currentNovelId || shadowPromptRunning.value) return;
    shadowPromptRunning.value = true;
    shadowPromptMessage.value = "";
    try {
      const { data } = await axios.post(
        `/novels/${currentNovelId}/narrative-shadow-prompt-audit`,
        null,
        {
          params: {
            evidence_limit: Number(drillEvidenceLimit.value),
          },
          silent: true,
        },
      );
      shadowPromptLatest.value = data?.data || null;
      shadowPromptMessage.value = `saved ${shadowPromptLatest.value?.decision || "audit"}`;
      await loadDiagnostics();
    } catch (error) {
      shadowPromptMessage.value = prefixedErrorMessage(
        "audit failed",
        error,
        "unknown error",
      );
    } finally {
      shadowPromptRunning.value = false;
    }
  }

  async function exportShadowPromptAudit(format) {
    const currentNovelId = unref(novelId);
    if (
      !currentNovelId ||
      shadowPromptExporting.value ||
      !shadowPromptLatest.value
    )
      return;
    shadowPromptExporting.value = true;
    shadowPromptMessage.value = "";
    try {
      await downloadNarrativeExport({
        currentNovelId,
        endpoint: "narrative-shadow-prompt-audit/export",
        fallbackFilename: `narrative-shadow-prompt-audit.${format}`,
        format,
        messageRef: shadowPromptMessage,
        prefix: "exported",
        unavailableSuffix: "; copy from response",
      });
    } catch (error) {
      shadowPromptMessage.value = prefixedErrorMessage(
        "export failed",
        error,
        "unknown error",
      );
    } finally {
      shadowPromptExporting.value = false;
    }
  }

  async function exportSnapshot(format) {
    const currentNovelId = unref(novelId);
    if (!currentNovelId || exportingSnapshot.value || !latestSnapshot.value)
      return;
    exportingSnapshot.value = true;
    snapshotMessage.value = "";
    try {
      await downloadNarrativeExport({
        currentNovelId,
        endpoint: "narrative-go-no-go/export",
        fallbackFilename: `narrative-go-no-go.${format}`,
        format,
        messageRef: snapshotMessage,
        prefix: "已导出",
        unavailableSuffix: "，请从响应内容复制",
      });
    } catch (error) {
      snapshotMessage.value = prefixedErrorMessage("导出失败", error);
    } finally {
      exportingSnapshot.value = false;
    }
  }

  async function runDrill() {
    const currentNovelId = unref(novelId);
    if (!canRunDrill.value || drillRunning.value) return;
    drillRunning.value = true;
    drillErrorMessage.value = "";
    try {
      const { data } = await axios.get(
        `/novels/${currentNovelId}/narrative-context-shadow/drill`,
        {
          params: {
            start_chapter: Number(drillStartChapter.value),
            end_chapter: Number(drillEndChapter.value),
            evidence_limit: Number(drillEvidenceLimit.value),
          },
          silent: true,
        },
      );
      drillResult.value = data?.data || null;
      await loadDiagnostics();
    } catch (error) {
      drillErrorMessage.value = prefixedErrorMessage("运行 drill 失败", error);
    } finally {
      drillRunning.value = false;
    }
  }

  function resetDiagnosticsState() {
    resetDiagnosticsStateRefs(diagnosticsStateRefs);
  }

  watch(
    () => unref(novelId),
    () => {
      resetDiagnosticsState();
      loadDiagnostics();
    },
  );

  onMounted(loadDiagnostics);

  return {
    loading,
    loaded,
    drillRunning,
    shadowPromptRunning,
    snapshotSaving,
    exportingSnapshot,
    shadowPromptExporting,
    errorMessage,
    drillErrorMessage,
    snapshotMessage,
    shadowPromptMessage,
    diagnostics,
    readiness,
    trend,
    promptPreview,
    shadowPromptLatest,
    shadowPromptTrend,
    drillResult,
    drillStartChapter,
    drillEndChapter,
    drillEvidenceLimit,
    readinessLabel,
    blockerItems,
    warningItems,
    hasContent,
    hasLlmCalls,
    goNoGoItems,
    goNoGoReady,
    goNoGoTitle,
    latestSnapshot,
    shadowPromptChecklist,
    shadowPromptRatio,
    drillValidationMessage,
    canRunDrill,
    loadDiagnostics,
    saveGoNoGoSnapshot,
    runShadowPromptAudit,
    exportShadowPromptAudit,
    exportSnapshot,
    runDrill,
  };
}
