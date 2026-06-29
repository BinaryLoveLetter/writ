/* eslint-disable no-console -- 生成进度轮询失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import { generatorResponseData } from "../utils/generatorProgress";
import { isRunningGenerationStatus } from "../utils/generatorView";

export function createGeneratorProgressPolling({
  taskId,
  isGenerating,
  isPaused,
  addLog,
  applyProgressState,
  syncTaskRunningState,
  setTerminalActions,
  maxPollFailures = 5,
}) {
  let pollInterval = null;
  let pollFailures = 0;
  const pollIntervalRef = {
    get current() {
      return pollInterval;
    },
  };

  function stopProgressPolling() {
    if (pollInterval) {
      clearInterval(pollInterval);
      pollInterval = null;
    }
  }

  function finishProgressPolling(status, failedChapters = 0) {
    stopProgressPolling();
    isGenerating.value = false;
    isPaused.value = false;
    setTerminalActions(status, failedChapters);
  }

  function pollProgress() {
    pollFailures = 0;
    pollInterval = setInterval(async () => {
      try {
        const response = await axios.get(`/generator/status/${taskId.value}`);
        pollFailures = 0;
        const status = generatorResponseData(response.data);
        applyProgressState(status);
        if (status.current_chapter > 0) {
          addLog(`正在生成第 ${status.current_chapter} 章...`, "info");
        }
        if (isRunningGenerationStatus(status.status)) {
          syncTaskRunningState(status.status);
        } else if (status.status === "completed") {
          finishProgressPolling("completed", status.failed_chapters);
          addLog("🎉 生成完成！", "success");
          showToast("小说生成完成！", "success");
        } else if (status.status === "failed") {
          finishProgressPolling("failed", status.failed_chapters);
          addLog("❌ 生成失败: " + status.error_message, "error");
          showToast("生成失败", "error");
        } else if (status.status === "cancelled") {
          finishProgressPolling("cancelled", status.failed_chapters);
          addLog("⚠️ 任务已取消", "warning");
        }
      } catch (error) {
        pollFailures++;
        console.error("获取进度失败:", error);
        if (pollFailures >= maxPollFailures) {
          stopProgressPolling();
          isGenerating.value = false;
          isPaused.value = false;
          addLog("❌ 连续获取进度失败，生成任务可能已中断", "error");
          showToast("服务器连接中断，请检查网络后重试", "error");
        }
      }
    }, 2000);
  }

  return { pollProgress, stopProgressPolling, pollIntervalRef };
}
