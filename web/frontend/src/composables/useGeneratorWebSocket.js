/* eslint-disable no-console -- WebSocket 消息解析失败需要保留本地诊断日志。 */
import { showToast } from "../utils/toast";
import { isRunningGenerationStatus } from "../utils/generatorView";

export function createGeneratorWebSocket({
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
}) {
  let ws = null;

  function closeWebSocket() {
    if (ws) {
      ws.close();
      ws = null;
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
        if (message.type !== "progress_update") return;

        const data = message.data;
        applyProgressState(data);
        if (data.current_chapter > 0) {
          addLog(`正在生成第 ${data.current_chapter} 章...`, "info");
        }
        if (isRunningGenerationStatus(data.status)) {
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
        !pollIntervalRef.current
      ) {
        addLog("⚠️ 生成任务中断，尝试轮询恢复", "warning");
        pollProgress();
      }
    };
  }

  return { connectWebSocket, closeWebSocket };
}
