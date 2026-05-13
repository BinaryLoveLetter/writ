import { ref, computed } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import { usePresetStore } from "../stores/preset";

const SCALE_PRESETS = [
  { value: "short_story", label: "20万短故事", detail: "67章·3卷", icon: "📖" },
  { value: "novella", label: "50万中篇", detail: "125章·5卷", icon: "📚" },
  { value: "novel", label: "80万长篇", detail: "200章·6卷", icon: "🗡" },
  { value: "long_novel", label: "100万超长篇", detail: "250章·8卷", icon: "⚔" },
  { value: "epic", label: "200万史诗", detail: "500章·10卷", icon: "👑" },
  { value: "custom", label: "自定义", detail: "自由配置", icon: "⚙" },
];

const PRESET_CONFIGS = {
  short_story: {
    total_chapters: 67,
    chapter_length: 3000,
    volumes: 3,
    chapters_per_volume: 22,
  },
  novella: {
    total_chapters: 125,
    chapter_length: 4000,
    volumes: 5,
    chapters_per_volume: 25,
  },
  novel: {
    total_chapters: 200,
    chapter_length: 4000,
    volumes: 6,
    chapters_per_volume: 33,
  },
  long_novel: {
    total_chapters: 250,
    chapter_length: 4000,
    volumes: 8,
    chapters_per_volume: 31,
  },
  epic: {
    total_chapters: 500,
    chapter_length: 4000,
    volumes: 10,
    chapters_per_volume: 50,
  },
};

const VOLUME_PRESET_MAP = {
  short_story: "短篇(20章)",
  novella: "中篇(50章)",
  novel: "长篇(100章)",
  long_novel: "超长篇(200章)",
  epic: "超长篇(200章)",
};

function unwrapResponse(response) {
  return response?.data?.data || response?.data || {};
}

function normalizeActionTarget(target = "") {
  if (!target) return "";
  let path = target;
  try {
    const parsed = new URL(target, baseOrigin());
    path = `${parsed.pathname}${parsed.search}`;
  } catch (e) {}
  return path.startsWith("/api/") ? path.slice(4) : path;
}

function baseOrigin() {
  if (typeof window !== "undefined" && window.location?.origin)
    return window.location.origin;
  return "http://localhost";
}

function formatExportFilename(novelId, format) {
  const extensionMap = {
    markdown: "md",
    json: "json",
    txt: "txt",
  };
  return `novel-${novelId || "export"}.${extensionMap[format] || format || "txt"}`;
}

function downloadTextFile(content, filename, mimeType) {
  if (
    typeof document === "undefined" ||
    typeof URL === "undefined" ||
    typeof URL.createObjectURL !== "function"
  ) {
    return false;
  }
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  return true;
}

export function useGenerator(novelId) {
  const selectedScale = ref("short_story");
  const volumeList = ref([]);
  const config = ref({
    total_chapters: 67,
    chapter_length: 3000,
    creativity: 0.7,
    max_concurrent: 3,
    enable_quality_check: true,
    auto_retry: true,
    max_retries: 2,
    api_rate_limit: 10,
    sequential_generation: true,
    context_window: 5,
    enable_volume_summary: true,
    chapter_timeout_seconds: 600,
  });

  const isGenerating = ref(false);
  const taskId = ref(null);
  const cancelling = ref(false);
  const isPaused = ref(false);
  const progressPercent = ref(0);
  const completedChapters = ref(0);
  const failedChapters = ref(0);
  const estimatedTimeRemaining = ref(null);
  const logs = ref([]);

  let pollInterval = null;
  let pipelinePollInterval = null;
  let ws = null;
  let pollFailures = 0;
  let pipelinePollFailures = 0;
  const MAX_POLL_FAILURES = 5;

  const estimatedWords = computed(() =>
    (
      (config.value.total_chapters * config.value.chapter_length) /
      10000
    ).toFixed(0),
  );

  const currentScaleLabel = computed(() => {
    const found = SCALE_PRESETS.find((p) => p.value === selectedScale.value);
    return found ? found.label : "自定义";
  });

  const isValid = computed(
    () =>
      config.value.total_chapters >= 1 &&
      config.value.total_chapters <= 1000 &&
      config.value.chapter_length >= 1000 &&
      config.value.chapter_length <= 10000 &&
      config.value.chapter_timeout_seconds >= 60 &&
      config.value.chapter_timeout_seconds <= 3600,
  );

  const estimatedTime = computed(() => {
    const minutesPerChapter = config.value.sequential_generation ? 3 : 1.5;
    const minutes = config.value.total_chapters * minutesPerChapter;
    if (minutes < 60) return `${Math.round(minutes)}分钟`;
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return `${hours}小时${mins > 0 ? mins + "分钟" : ""}`;
  });

  const estimatedCost = computed(() => {
    const totalTokens =
      config.value.total_chapters * config.value.chapter_length * 1.5;
    return ((totalTokens / 1000) * 0.005).toFixed(2);
  });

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
    config.value.total_chapters = preset.total_chapters;
    config.value.chapter_length = preset.chapter_length;
    config.value.sequential_generation = true;
    config.value.context_window = scale === "short_story" ? 3 : 5;
    config.value.enable_volume_summary = true;

    try {
      const presetStore = usePresetStore();
      const backendKey = VOLUME_PRESET_MAP[scale];
      const backendVolumes = presetStore.volumePresets?.[backendKey];
      if (
        backendVolumes &&
        Array.isArray(backendVolumes) &&
        backendVolumes.length > 0
      ) {
        volumeList.value = backendVolumes.map((v) => ({
          volume_number: v.volume_number,
          title: v.title || `第${v.volume_number}卷`,
          outline: v.outline || "",
          start_chapter: v.start_chapter,
          end_chapter: v.end_chapter,
        }));
        return;
      }
    } catch (e) {}

    buildVolumeList(
      preset.volumes,
      preset.chapters_per_volume,
      preset.total_chapters,
    );
  }

  function buildVolumeList(volumeCount, chaptersPerVolume, totalChapters) {
    volumeList.value = [];
    let chapterOffset = 1;
    for (let i = 1; i <= volumeCount; i++) {
      const isLast = i === volumeCount;
      const chaptersInVolume = isLast
        ? totalChapters - chapterOffset + 1
        : Math.min(chaptersPerVolume, totalChapters - chapterOffset + 1);
      volumeList.value.push({
        volume_number: i,
        title: `第${i}卷`,
        outline: "",
        start_chapter: chapterOffset,
        end_chapter: chapterOffset + chaptersInVolume - 1,
      });
      chapterOffset += chaptersInVolume;
      if (chapterOffset > totalChapters) break;
    }
  }

  function addLog(message, type = "info") {
    logs.value.push({
      message: `[${new Date().toLocaleTimeString()}] ${message}`,
      type,
    });
  }

  function currentNovelId() {
    if (typeof novelId === "function") return novelId();
    return novelId?.value || novelId || "";
  }

  function syncTaskRunningState(status) {
    if (status === "paused") {
      isGenerating.value = true;
      isPaused.value = true;
    } else if (status === "running" || status === "pending") {
      isGenerating.value = true;
      isPaused.value = false;
    }
  }

  async function startGeneration() {
    try {
      isGenerating.value = true;
      pipelineNextActions.value = [];
      pipelineActionResult.value = null;
      addLog("正在启动生成任务...", "info");

      const payload = {
        novel_id: currentNovelId(),
        total_chapters: config.value.total_chapters,
        chapter_length: config.value.chapter_length,
        creativity: config.value.creativity,
        max_concurrent: config.value.max_concurrent,
        enable_quality_check: config.value.enable_quality_check,
        auto_retry: config.value.auto_retry,
        max_retries: config.value.max_retries,
        api_rate_limit: config.value.api_rate_limit,
        sequential_generation: config.value.sequential_generation,
        context_window: config.value.context_window,
        enable_volume_summary: config.value.enable_volume_summary,
        chapter_timeout_seconds: config.value.chapter_timeout_seconds,
      };

      if (selectedScale.value !== "custom") payload.scale = selectedScale.value;
      if (volumeList.value.length > 0) payload.volumes = volumeList.value;

      const response = await axios.post("/generator/start", payload);
      const d = response.data.data;
      taskId.value = d.task_id;
      isPaused.value = false;
      addLog(`✅ 任务已启动: ${taskId.value}`, "success");
      addLog(d.message, "info");
      addLog(`生成模式: ${d.generation_mode}`, "info");
      connectWebSocket();
    } catch (error) {
      console.error("启动生成失败:", error);
      showToast(
        "启动失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
      isGenerating.value = false;
      isPaused.value = false;
    }
  }

  function pollProgress() {
    pollFailures = 0;
    pollInterval = setInterval(async () => {
      try {
        const response = await axios.get(`/generator/status/${taskId.value}`);
        pollFailures = 0;
        const status = response.data.data;
        progressPercent.value = status.progress_percent;
        completedChapters.value = status.completed_chapters;
        failedChapters.value = status.failed_chapters;
        estimatedTimeRemaining.value = status.estimated_time_remaining;
        if (status.current_chapter > 0)
          addLog(`正在生成第 ${status.current_chapter} 章...`, "info");
        if (
          status.status === "paused" ||
          status.status === "running" ||
          status.status === "pending"
        ) {
          syncTaskRunningState(status.status);
        } else if (status.status === "completed") {
          clearInterval(pollInterval);
          pollInterval = null;
          isGenerating.value = false;
          isPaused.value = false;
          setTerminalActions("completed", status.failed_chapters);
          addLog("🎉 生成完成！", "success");
          showToast("小说生成完成！", "success");
        } else if (status.status === "failed") {
          clearInterval(pollInterval);
          pollInterval = null;
          isGenerating.value = false;
          isPaused.value = false;
          setTerminalActions("failed", status.failed_chapters);
          addLog("❌ 生成失败: " + status.error_message, "error");
          showToast("生成失败", "error");
        } else if (status.status === "cancelled") {
          clearInterval(pollInterval);
          pollInterval = null;
          isGenerating.value = false;
          isPaused.value = false;
          setTerminalActions("cancelled", status.failed_chapters);
          addLog("⚠️ 任务已取消", "warning");
        }
      } catch (error) {
        pollFailures++;
        console.error("获取进度失败:", error);
        if (pollFailures >= MAX_POLL_FAILURES) {
          clearInterval(pollInterval);
          pollInterval = null;
          isGenerating.value = false;
          isPaused.value = false;
          addLog("❌ 连续获取进度失败，生成任务可能已中断", "error");
          showToast("服务器连接中断，请检查网络后重试", "error");
        }
      }
    }, 2000);
  }

  async function cancelTask() {
    cancelling.value = true;
    try {
      await axios.post(`/generator/cancel/${taskId.value}`);
      isPaused.value = false;
      addLog("正在取消任务...", "warning");
    } catch (error) {
      console.error("取消失败:", error);
      showToast("取消失败", "error");
    } finally {
      cancelling.value = false;
    }
  }

  async function pauseTask() {
    if (!taskId.value) {
      showToast("暂无可暂停的生成任务", "warning");
      return;
    }

    try {
      await axios.post(`/generator/pause/${taskId.value}`);
      isPaused.value = true;
      addLog("⏸️ 任务已暂停", "warning");
    } catch (error) {
      console.error("暂停失败:", error);
      showToast("暂停失败", "error");
    }
  }

  async function continueTask() {
    if (!taskId.value) {
      showToast("暂无可继续的生成任务", "warning");
      return;
    }

    try {
      await axios.post(`/generator/continue/${taskId.value}`);
      isPaused.value = false;
      addLog("▶️ 任务已继续", "success");
    } catch (error) {
      console.error("继续失败:", error);
      showToast("继续失败", "error");
    }
  }

  function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    let wsUrl = `${protocol}//${window.location.host}/api/ws/generator/${taskId.value}`;
    const authToken = localStorage.getItem("auth_token") || "";
    if (authToken) {
      wsUrl += `?token=${encodeURIComponent(authToken)}`;
    }
    ws = new WebSocket(wsUrl);
    ws.onopen = () => addLog("🔌 WebSocket连接已建立", "success");
    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === "progress_update") {
          const data = message.data;
          progressPercent.value = data.progress_percent;
          completedChapters.value = data.completed_chapters;
          failedChapters.value = data.failed_chapters;
          estimatedTimeRemaining.value = data.estimated_time_remaining;
          if (data.current_chapter > 0)
            addLog(`正在生成第 ${data.current_chapter} 章...`, "info");
          if (
            data.status === "paused" ||
            data.status === "running" ||
            data.status === "pending"
          ) {
            syncTaskRunningState(data.status);
          } else if (data.status === "completed") {
            addLog("🎉 生成完成！", "success");
            showToast("小说生成完成！", "success");
            isGenerating.value = false;
            isPaused.value = false;
            setTerminalActions("completed", data.failed_chapters);
            cleanup();
          } else if (data.status === "failed") {
            addLog("❌ 生成失败", "error");
            showToast("生成失败", "error");
            isGenerating.value = false;
            isPaused.value = false;
            setTerminalActions("failed", data.failed_chapters);
          } else if (data.status === "cancelled") {
            addLog("⚠️ 任务已取消", "warning");
            isGenerating.value = false;
            isPaused.value = false;
            setTerminalActions("cancelled", data.failed_chapters);
          }
        }
      } catch (error) {
        console.error("WebSocket消息解析失败:", error);
      }
    };
    ws.onerror = () => {
      addLog("⚠️ WebSocket连接错误，切换到轮询模式", "warning");
      cleanup();
      pollProgress();
    };
    ws.onclose = () => {
      addLog("🔌 WebSocket连接已关闭", "info");
      if (
        isGenerating.value &&
        completedChapters.value < config.value.total_chapters &&
        !pollInterval
      ) {
        addLog("⚠️ 生成任务中断，尝试轮询恢复", "warning");
        pollProgress();
      }
    };
  }

  function formatTime(seconds) {
    if (!seconds) return "--";
    if (seconds < 60) return `${seconds}秒`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`;
    const hours = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    return `${hours}小时${mins}分钟`;
  }

  function cleanup() {
    if (pollInterval) {
      clearInterval(pollInterval);
      pollInterval = null;
    }
    if (pipelinePollInterval) {
      clearInterval(pipelinePollInterval);
      pipelinePollInterval = null;
    }
    if (ws) {
      ws.close();
      ws = null;
    }
  }

  const checkpoints = ref([]);
  const pipelineId = ref(null);
  const pipelineStatus = ref(null);
  const pipelineNextActions = ref([]);
  const pipelineActionRunning = ref("");
  const pipelineActionResult = ref(null);

  function buildTerminalActions(status, failedCount = 0) {
    const id = currentNovelId();
    if (!id) return [];
    if (status === "completed" && Number(failedCount || 0) > 0) {
      return [
        {
          action: "review_failed_chapters",
          method: "GET",
          target: `/api/novels/health/${id}`,
          description: "查看缺失或失败章节，修复后再运行发布检查。",
        },
        {
          action: "resume_or_regenerate",
          method: "GET",
          target: "/api/generator/checkpoints",
          description:
            "检查是否有可恢复断点；没有断点时回到章节列表处理失败章节。",
        },
      ];
    }
    if (status === "completed") {
      return [
        {
          action: "self_check_queue",
          method: "GET",
          target: `/api/chapters/self-check-queue/${id}?action_type=all&limit=20`,
          description:
            "发布检查前预览生成后自检队列；这里只做 dry-run，真正执行仍需显式确认 LLM。",
        },
        {
          action: "publish_readiness",
          method: "GET",
          target: `/api/novels/${id}/publish-readiness`,
          description:
            "运行发布前硬性检查，确认完整度、质量门槛和规则审计结果。",
        },
        {
          action: "export",
          method: "GET",
          target: `/api/novels/${id}/publish-export?format=txt`,
          description: "发布检查通过后导出 TXT；未通过时不会下载半成品。",
        },
      ];
    }
    if (status === "failed" || status === "cancelled") {
      return [
        {
          action: "inspect_checkpoint",
          method: "GET",
          target: "/api/generator/checkpoints",
          description: "检查是否有可恢复断点。",
        },
      ];
    }
    return [];
  }

  function setTerminalActions(status, failedCount = 0) {
    pipelineNextActions.value = buildTerminalActions(status, failedCount);
  }

  async function fetchCheckpoints() {
    try {
      const res = await axios.get("/generator/checkpoints");
      checkpoints.value = res.data.data || [];
    } catch (error) {
      console.error("获取断点失败:", error);
    }
  }

  async function resumeFromCheckpoint(checkpointTaskId) {
    try {
      addLog("正在从断点恢复...", "info");
      const res = await axios.post(`/generator/resume/${checkpointTaskId}`);
      const d = res.data.data;
      taskId.value = d.new_task_id || d.task_id;
      isGenerating.value = true;
      isPaused.value = false;
      addLog(`✅ 已从第 ${d.resumed_from_chapter} 章恢复`, "success");
      connectWebSocket();
      return d;
    } catch (error) {
      showToast("断点续传失败", "error");
      return null;
    }
  }

  function logPipelineNextActions(actions = []) {
    actions.slice(0, 3).forEach((action) => {
      if (!action?.description) return;
      addLog(
        `下一步: ${action.description}`,
        action.action === "publish_readiness" ? "success" : "info",
      );
    });
  }

  async function runPipelineAction(action) {
    if (!action?.action) return null;
    pipelineActionRunning.value = action.action;
    try {
      const id = currentNovelId();
      if (action.action === "publish_readiness") {
        const target = normalizeActionTarget(
          action.target || `/api/novels/${id}/publish-readiness`,
        );
        const readiness = unwrapResponse(await axios.get(target));
        const summary = readiness.summary || {};
        pipelineActionResult.value = { action: action.action, data: readiness };
        const issueText = `${summary.blockers || 0} 阻断 / ${summary.warnings || 0} 警告`;
        addLog(
          `发布检查${readiness.passed ? "通过" : "未通过"}：${readiness.score ?? 0}/100，${issueText}`,
          readiness.passed ? "success" : "warning",
        );
        showToast(
          readiness.passed ? "发布检查通过" : "发布检查未通过，请查看阻断项",
          readiness.passed ? "success" : "warning",
        );
        return readiness;
      }

      if (action.action === "self_check_queue") {
        const target = normalizeActionTarget(
          action.target ||
            `/api/chapters/self-check-queue/${id}?action_type=all&limit=20`,
        );
        const queue = unwrapResponse(await axios.get(target));
        const summary = queue.summary || {};
        pipelineActionResult.value = { action: action.action, data: queue };
        const total = summary.total_items || 0;
        const estimated = summary.estimated_total_llm_calls || 0;
        addLog(
          `自检队列预览完成：${total} 项待处理，预计 ${estimated} 次 LLM；执行仍需确认`,
          total > 0 ? "warning" : "success",
        );
        showToast(
          total > 0 ? "发现待处理自检队列" : "自检队列已清空",
          total > 0 ? "warning" : "success",
        );
        return queue;
      }

      if (action.action === "export") {
        const target = normalizeActionTarget(
          action.target || `/api/novels/${id}/publish-export?format=txt`,
        );
        const exported = unwrapResponse(await axios.get(target));
        if (exported.ready === false) {
          const readiness = exported.readiness || {};
          const summary = readiness.summary || {};
          pipelineActionResult.value = {
            action: action.action,
            data: exported,
          };
          addLog(
            `发布检查未通过，已阻止导出：${summary.blockers || 0} 阻断 / ${summary.warnings || 0} 警告`,
            "warning",
          );
          showToast("发布检查未通过，未导出半成品", "warning");
          return { ready: false, readiness };
        }

        const exportPayload = exported.export || exported;
        const format =
          new URL(target, baseOrigin()).searchParams.get("format") || "txt";
        let content =
          exportPayload.content ||
          exportPayload.export?.content ||
          exportPayload;
        if (typeof content !== "string") {
          content = JSON.stringify(
            exportPayload.export || exportPayload,
            null,
            2,
          );
        }
        const mimeType =
          exportPayload.mime_type ||
          (format === "markdown"
            ? "text/markdown"
            : format === "json"
              ? "application/json"
              : "text/plain");
        const downloaded = downloadTextFile(
          content,
          exportPayload.filename || formatExportFilename(id, format),
          mimeType,
        );
        pipelineActionResult.value = {
          action: action.action,
          data: { ready: true, format, downloaded },
        };
        addLog(
          `已准备 ${format.toUpperCase()} 导出${downloaded ? "并触发下载" : ""}`,
          "success",
        );
        showToast(`已导出 ${format.toUpperCase()}`, "success");
        return { ready: true, format, downloaded };
      }

      if (
        action.action === "inspect_checkpoint" ||
        action.action === "resume_or_regenerate"
      ) {
        await fetchCheckpoints();
        const available = checkpoints.value.filter(
          (checkpoint) => !checkpoint.novel_id || checkpoint.novel_id === id,
        );
        pipelineActionResult.value = { action: action.action, data: available };
        addLog(
          `断点检查完成：发现 ${available.length} 个当前小说可恢复断点`,
          available.length > 0 ? "warning" : "info",
        );
        showToast(
          available.length > 0 ? "发现可恢复断点" : "当前小说暂无可恢复断点",
          available.length > 0 ? "warning" : "info",
        );
        return available;
      }

      if (action.action === "review_failed_chapters") {
        const target = normalizeActionTarget(
          action.target || `/api/novels/health/${id}`,
        );
        const health = unwrapResponse(await axios.get(target));
        pipelineActionResult.value = { action: action.action, data: health };
        addLog(
          `健康度复查完成：${health.overall_health ?? "--"}/100，请在任务中心或章节列表处理失败章节`,
          "info",
        );
        showToast("已刷新健康度结果", "info");
        return health;
      }

      const target = normalizeActionTarget(action.target);
      if (!target) return null;
      const method = (action.method || "GET").toLowerCase();
      const response =
        method === "post" ? await axios.post(target) : await axios.get(target);
      const data = unwrapResponse(response);
      pipelineActionResult.value = { action: action.action, data };
      addLog(
        `已执行后续动作：${action.description || action.action}`,
        "success",
      );
      return data;
    } catch (error) {
      console.error("执行后续动作失败:", error);
      addLog(`后续动作失败：${action.description || action.action}`, "error");
      showToast("后续动作执行失败", "error");
      return null;
    } finally {
      pipelineActionRunning.value = "";
    }
  }

  function applyPipelineStatus(data) {
    pipelineStatus.value = data;
    pipelineNextActions.value = data.next_actions || [];

    const progress = data.generation_progress;
    if (progress) {
      taskId.value = progress.task_id || taskId.value;
      progressPercent.value = progress.progress_percent || 0;
      completedChapters.value = progress.completed_chapters || 0;
      failedChapters.value = progress.failed_chapters || 0;
      estimatedTimeRemaining.value = progress.estimated_time_remaining || null;
      syncTaskRunningState(progress.status);
    }

    if (data.status === "completed") {
      isGenerating.value = false;
      isPaused.value = false;
      if (pipelinePollInterval) {
        clearInterval(pipelinePollInterval);
        pipelinePollInterval = null;
      }
      addLog("🎉 一键全流程生成完成", "success");
      logPipelineNextActions(pipelineNextActions.value);
    } else if (data.status === "completed_with_issues") {
      isGenerating.value = false;
      isPaused.value = false;
      if (pipelinePollInterval) {
        clearInterval(pipelinePollInterval);
        pipelinePollInterval = null;
      }
      addLog("⚠️ 一键全流程完成，但存在失败章节或待处理事项", "warning");
      logPipelineNextActions(pipelineNextActions.value);
    } else if (data.status === "failed") {
      isGenerating.value = false;
      isPaused.value = false;
      if (pipelinePollInterval) {
        clearInterval(pipelinePollInterval);
        pipelinePollInterval = null;
      }
      addLog("❌ 一键全流程失败: " + (data.error || "未知错误"), "error");
      logPipelineNextActions(pipelineNextActions.value);
    } else if (data.status === "cancelled") {
      isGenerating.value = false;
      isPaused.value = false;
      if (pipelinePollInterval) {
        clearInterval(pipelinePollInterval);
        pipelinePollInterval = null;
      }
      addLog("⚠️ 一键全流程已取消", "warning");
      logPipelineNextActions(pipelineNextActions.value);
    }
  }

  async function fetchPipelineStatus(id = pipelineId.value) {
    if (!id) return null;
    const res = await axios.get(`/generator/pipeline/${id}`);
    const data = res.data.data;
    applyPipelineStatus(data);
    return data;
  }

  function pollPipelineStatus() {
    if (!pipelineId.value) return;
    pipelinePollFailures = 0;
    if (pipelinePollInterval) clearInterval(pipelinePollInterval);
    pipelinePollInterval = setInterval(async () => {
      try {
        await fetchPipelineStatus();
        pipelinePollFailures = 0;
      } catch (error) {
        pipelinePollFailures++;
        console.error("获取全流程状态失败:", error);
        if (pipelinePollFailures >= MAX_POLL_FAILURES) {
          clearInterval(pipelinePollInterval);
          pipelinePollInterval = null;
          addLog("❌ 连续获取全流程状态失败，请稍后手动刷新", "error");
        }
      }
    }, 3000);
  }

  async function oneClickGenerate(params) {
    try {
      isGenerating.value = true;
      isPaused.value = false;
      pipelineActionResult.value = null;
      addLog("正在启动一键全流程生成...", "info");
      const res = await axios.post("/generator/one-click", params);
      const d = res.data.data;
      pipelineId.value = d.pipeline_id;
      pipelineStatus.value = null;
      pipelineNextActions.value = [];
      addLog(`✅ 全流程已启动: ${d.pipeline_id}`, "success");
      addLog(`小说ID: ${d.novel_id}`, "info");
      pollPipelineStatus();
      return d;
    } catch (error) {
      showToast(
        "一键生成失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
      isGenerating.value = false;
      isPaused.value = false;
    }
  }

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
    } catch (e) {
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
    volumeCount,
    estimatedWords,
    currentScaleLabel,
    isValid,
    estimatedTime,
    estimatedCost,
    applyPreset,
    startGeneration,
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
