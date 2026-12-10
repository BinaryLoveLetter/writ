import { ref, computed } from "vue";
import { usePresetStore } from "../stores/preset";
import axios from "../utils/axios";
import { createGeneratorPipelineActions } from "./useGeneratorPipelineActions";
import { createGeneratorPipelineStatus } from "./useGeneratorPipelineStatus";
import { createGeneratorProgressPolling } from "./useGeneratorProgressPolling";
import { createGeneratorStartActions } from "./useGeneratorStartActions";
import { createGeneratorTaskActions } from "./useGeneratorTaskActions";
import { createGeneratorWebSocket } from "./useGeneratorWebSocket";
import {
  applyPresetConfig,
  buildTerminalActions,
  buildVolumeListItems,
  DEFAULT_GENERATOR_CONFIG,
  estimatedGenerationCost,
  estimatedGenerationTime,
  estimatedWordsForConfig,
  formatDuration,
  isGeneratorConfigValid,
  isRunningGenerationStatus,
  normalizeBackendVolumes,
  normalizedGenerationProgress,
  PRESET_CONFIGS,
  SCALE_PRESETS,
  scaleLabel,
  VOLUME_PRESET_MAP,
} from "../utils/generatorView";
import {
  loadGeneratorPreferences,
  saveGeneratorPreferences,
} from "../utils/generatorPreferences";
import { showToast } from "../utils/toast";

export function useGenerator(novelId) {
  const selectedScale = ref("short_story");
  const volumeList = ref([]);
  const config = ref({ ...DEFAULT_GENERATOR_CONFIG });

  const isGenerating = ref(false);
  const taskId = ref(null);
  const cancelling = ref(false);
  const isPaused = ref(false);
  const progressPercent = ref(0);
  const completedChapters = ref(0);
  const failedChapters = ref(0);
  const estimatedTimeRemaining = ref(null);
  const logs = ref([]);
  const providerPreflight = ref(null);
  const providerPreflightRunning = ref(false);
  const generationReadiness = ref(null);
  const generationReadinessRunning = ref(false);

  const MAX_POLL_FAILURES = 5;

  const estimatedWords = computed(() => estimatedWordsForConfig(config.value));

  const currentScaleLabel = computed(() => scaleLabel(selectedScale.value));

  const isValid = computed(() => isGeneratorConfigValid(config.value));

  const estimatedTime = computed(() => estimatedGenerationTime(config.value));

  const estimatedCost = computed(() => estimatedGenerationCost(config.value));

  const volumeCount = computed(() => {
    if (selectedScale.value === "custom") return 0;
    return volumeList.value.length;
  });

  function applyPreset(scale) {
    selectedScale.value = scale;
    if (scale === "custom") {
      volumeList.value = [];
      return;
    }
    const preset = PRESET_CONFIGS[scale];
    if (!preset) return;
    applyPresetConfig(config.value, scale, preset);

    try {
      const presetStore = usePresetStore();
      const backendKey = VOLUME_PRESET_MAP[scale];
      const backendVolumes = presetStore.volumePresets?.[backendKey];
      if (
        backendVolumes &&
        Array.isArray(backendVolumes) &&
        backendVolumes.length > 0
      ) {
        volumeList.value = normalizeBackendVolumes(backendVolumes);
        return;
      }
    } catch {}

    buildVolumeList(
      preset.volumes,
      preset.chapters_per_volume,
      preset.total_chapters,
    );
  }

  function restorePreferences() {
    const saved = loadGeneratorPreferences();
    if (!saved) {
      applyPreset("short_story");
      return false;
    }
    selectedScale.value = saved.selectedScale;
    config.value = saved.config;
    volumeList.value = saved.volumeList;
    if (saved.selectedScale !== "custom" && saved.volumeList.length === 0) {
      applyPreset(saved.selectedScale);
    }
    return true;
  }

  function rememberPreferences() {
    return saveGeneratorPreferences({
      selectedScale: selectedScale.value,
      config: config.value,
      volumeList: volumeList.value,
    });
  }

  function buildVolumeList(volumeCount, chaptersPerVolume, totalChapters) {
    volumeList.value = buildVolumeListItems(
      volumeCount,
      chaptersPerVolume,
      totalChapters,
    );
  }

  function addLog(message, type = "info") {
    logs.value.push({
      message: `[${new Date().toLocaleTimeString()}] ${message}`,
      type,
    });
  }

  async function runProviderPreflight() {
    if (providerPreflightRunning.value) return false;
    providerPreflightRunning.value = true;
    providerPreflight.value = null;
    addLog("正在执行生成前 API 预检...", "info");
    try {
      const response = await axios.post("/config/preflight", {
        task_type: "generation",
        timeout_seconds: 20,
      });
      const result = response?.data?.data || response?.data || {};
      providerPreflight.value = result;
      if (result.success) {
        addLog("生成前 API 预检通过。", "success");
        showToast("生成前 API 预检通过", "success", 4000);
        return true;
      }
      const message = result.operator_message || "生成前 API 预检失败。";
      addLog(`生成前 API 预检失败：${message}`, "warning");
      showToast(message, "warning", 6000);
      return false;
    } catch (error) {
      const message =
        error?.response?.data?.detail ||
        error?.message ||
        "生成前 API 预检失败。";
      providerPreflight.value = {
        success: false,
        category: "frontend_request_failed",
        operator_message: message,
      };
      addLog(`生成前 API 预检失败：${message}`, "warning");
      showToast(message, "warning", 6000);
      return false;
    } finally {
      providerPreflightRunning.value = false;
    }
  }

  async function runLocalGenerationReadiness() {
    const id = currentNovelId();
    if (!id || generationReadinessRunning.value) return false;
    generationReadinessRunning.value = true;
    addLog("正在执行本地生成前准备检查...", "info");
    try {
      const response = await axios.get(`/novels/${id}/generation-readiness`, {
        silent: true,
        params: {
          target_chapters: config.value.total_chapters,
          chapter_length: config.value.chapter_length,
          long_serial_mode: Boolean(config.value.long_serial_mode),
        },
      });
      const result = response?.data?.data || response?.data || {};
      generationReadiness.value = result;
      const status = result?.summary?.local_status || "unknown";
      if (status === "ready") {
        addLog("本地生成前准备检查通过。", "success");
      } else {
        addLog(`本地生成前准备检查需要处理：${status}`, "warning");
      }
      return status === "ready";
    } catch (error) {
      const message =
        error?.response?.data?.detail ||
        error?.message ||
        "本地生成前准备检查失败。";
      generationReadiness.value = {
        summary: { local_status: "failed", needs_action: true },
        error_message: message,
      };
      addLog(`本地生成前准备检查失败：${message}`, "warning");
      showToast(message, "warning", 6000);
      return false;
    } finally {
      generationReadinessRunning.value = false;
    }
  }

  async function runGenerationReadiness() {
    if (generationReadinessRunning.value || providerPreflightRunning.value)
      return false;
    const localReady = await runLocalGenerationReadiness();
    const providerReady = await runProviderPreflight();
    if (localReady && providerReady) {
      showToast("生成前一键预检通过", "success", 4000);
      return true;
    }
    if (
      providerReady &&
      generationReadiness.value?.summary?.local_status !== "blocked"
    ) {
      showToast("生成前一键预检完成，存在可人工确认的提示项", "warning", 6000);
      return false;
    }
    showToast("生成前一键预检完成，请处理提示项后再正式生成", "warning", 6000);
    return false;
  }

  async function ensureGenerationReadinessBeforeStart() {
    if (!generationReadiness.value || !providerPreflight.value?.success) {
      addLog("正式启动前自动执行一键预检...", "info");
      await runGenerationReadiness();
    }

    if (!providerPreflight.value?.success) {
      const message =
        providerPreflight.value?.operator_message ||
        "Provider/API 预检未通过，已阻止启动生成。";
      addLog(`启动已阻止：${message}`, "warning");
      showToast(message, "warning", 6000);
      return false;
    }

    const readiness = generationReadiness.value;
    const localStatus = readiness?.summary?.local_status || "unknown";
    if (!readiness || localStatus === "failed") {
      const message = "生成前本地准备状态不可用，已阻止启动生成。";
      addLog(message, "warning");
      showToast(message, "warning", 6000);
      return false;
    }

    if (localStatus === "blocked") {
      const message =
        "生成前预检存在阻断项，请先处理起点发布合规或章节阻断问题。";
      addLog(message, "warning");
      showToast(message, "warning", 6000);
      return false;
    }

    if (["action_required", "review"].includes(localStatus)) {
      const message = buildReadinessWarningMessage(readiness);
      const confirmed =
        typeof window !== "undefined" && typeof window.confirm === "function"
          ? window.confirm(`${message}\n\n确认仍要开始生成？`)
          : false;
      if (!confirmed) {
        addLog("生成前预检存在提示项，用户取消启动。", "warning");
        showToast("已取消启动生成，请先处理预检提示项。", "warning", 5000);
        return false;
      }
      addLog("生成前预检存在提示项，用户确认继续启动。", "warning");
    }

    return true;
  }

  async function startSegmentedGeneration(runConfig) {
    if (!runConfig) return false;
    const label = runConfig.label || "分段试跑";
    if (runConfig.requires_readiness_gate !== false) {
      generationReadiness.value = null;
      providerPreflight.value = null;
      addLog("分段任务将重新执行生成前预检，避免复用上一批缓存结果。", "info");
    }
    addLog(
      `准备启动${label}：第${runConfig.start_chapter || 1}-${runConfig.end_chapter || runConfig.total_chapters}章。`,
      "info",
    );
    return startGeneration(runConfig);
  }

  function buildReadinessWarningMessage(readiness) {
    const parts = [];
    const selfCheck = readiness?.self_check || {};
    const stageHealth = readiness?.story_scale_health || {};
    const publishCompliance = readiness?.publish_compliance || {};
    if (selfCheck.status === "action_required") {
      parts.push(
        `自检覆盖需处理：缺失 ${selfCheck.missing_count || 0}，异常 ${selfCheck.invalid_count || 0}，低分 ${selfCheck.low_score_count || 0}`,
      );
    }
    if (stageHealth.status === "due") {
      parts.push(`分型阶段体检到期：${stageHealth.check_type || "阶段体检"}`);
    }
    if (publishCompliance.status === "review") {
      parts.push(
        `起点发布合规需复核：警告 ${publishCompliance.warning_count || 0}，起点项 ${publishCompliance.qidian_issue_count || 0}`,
      );
    }
    if (!parts.length) parts.push("生成前预检存在提示项。");
    return `生成前预检未完全通过：${parts.join("；")}`;
  }

  function currentNovelId() {
    if (typeof novelId === "function") return novelId();
    if (novelId && typeof novelId === "object" && "value" in novelId) {
      return novelId.value || "";
    }
    return novelId || "";
  }

  function syncTaskRunningState(status) {
    if (status === "paused") {
      isGenerating.value = true;
      isPaused.value = true;
    } else if (isRunningGenerationStatus(status)) {
      isGenerating.value = true;
      isPaused.value = false;
    }
  }

  function applyProgressState(progress, { syncTaskId = false } = {}) {
    const normalized = normalizedGenerationProgress(progress, {
      task_id: taskId.value,
    });
    if (syncTaskId) taskId.value = normalized.task_id || taskId.value;
    progressPercent.value = normalized.progress_percent;
    completedChapters.value = normalized.completed_chapters;
    failedChapters.value = normalized.failed_chapters;
    estimatedTimeRemaining.value = normalized.estimated_time_remaining;
  }

  function formatTime(seconds) {
    return formatDuration(seconds);
  }

  function cleanup() {
    stopProgressPolling();
    stopPipelinePolling();
    closeWebSocket();
  }

  const checkpoints = ref([]);
  const pipelineId = ref(null);
  const pipelineStatus = ref(null);
  const pipelineNextActions = ref([]);
  const pipelineActionRunning = ref("");
  const pipelineActionResult = ref(null);

  const { pollProgress, stopProgressPolling, pollIntervalRef } =
    createGeneratorProgressPolling({
      taskId,
      isGenerating,
      isPaused,
      addLog,
      applyProgressState,
      syncTaskRunningState,
      setTerminalActions,
      maxPollFailures: MAX_POLL_FAILURES,
    });

  const { connectWebSocket, closeWebSocket } = createGeneratorWebSocket({
    taskId,
    config,
    isGenerating,
    isPaused,
    completedChapters,
    pollIntervalRef,
    addLog,
    applyProgressState,
    syncTaskRunningState,
    setTerminalActions,
    pollProgress,
    cleanup,
  });

  const { startGeneration } = createGeneratorStartActions({
    currentNovelId,
    selectedScale,
    volumeList,
    config,
    taskId,
    isGenerating,
    isPaused,
    pipelineNextActions,
    pipelineActionResult,
    addLog,
    connectWebSocket,
    ensureStartReadiness: ensureGenerationReadinessBeforeStart,
  });

  function setTerminalActions(status, failedCount = 0) {
    pipelineNextActions.value = buildTerminalActions(
      currentNovelId(),
      status,
      failedCount,
    );
  }

  const {
    cancelTask,
    pauseTask,
    continueTask,
    fetchCheckpoints,
    resumeFromCheckpoint,
  } = createGeneratorTaskActions({
    taskId,
    cancelling,
    isGenerating,
    isPaused,
    checkpoints,
    addLog,
    connectWebSocket,
  });

  const { runPipelineAction } = createGeneratorPipelineActions({
    currentNovelId,
    checkpoints,
    fetchCheckpoints,
    addLog,
    pipelineActionResult,
    pipelineActionRunning,
  });

  const { fetchPipelineStatus, oneClickGenerate, stopPipelinePolling } =
    createGeneratorPipelineStatus({
      pipelineId,
      pipelineStatus,
      pipelineNextActions,
      pipelineActionResult,
      isGenerating,
      isPaused,
      addLog,
      applyProgressState,
      syncTaskRunningState,
      maxPollFailures: MAX_POLL_FAILURES,
    });

  function reset() {
    cleanup();
    isGenerating.value = false;
    isPaused.value = false;
    logs.value = [];
    pipelineNextActions.value = [];
    pipelineActionResult.value = null;
    pipelineActionRunning.value = "";
  }

  function getThrillDensityPresets() {
    try {
      const presetStore = usePresetStore();
      return presetStore.thrillDensity || {};
    } catch {
      return {};
    }
  }

  return {
    scalePresets: SCALE_PRESETS,
    selectedScale,
    volumeList,
    config,
    isGenerating,
    taskId,
    cancelling,
    isPaused,
    progressPercent,
    completedChapters,
    failedChapters,
    estimatedTimeRemaining,
    logs,
    providerPreflight,
    providerPreflightRunning,
    generationReadiness,
    generationReadinessRunning,
    volumeCount,
    estimatedWords,
    currentScaleLabel,
    isValid,
    estimatedTime,
    estimatedCost,
    applyPreset,
    restorePreferences,
    rememberPreferences,
    startGeneration,
    startSegmentedGeneration,
    runProviderPreflight,
    runGenerationReadiness,
    cancelTask,
    pauseTask,
    continueTask,
    formatTime,
    addLog,
    cleanup,
    reset,
    checkpoints,
    pipelineId,
    pipelineStatus,
    pipelineNextActions,
    pipelineActionRunning,
    pipelineActionResult,
    fetchCheckpoints,
    resumeFromCheckpoint,
    fetchPipelineStatus,
    oneClickGenerate,
    runPipelineAction,
    getThrillDensityPresets,
  };
}
