/* eslint-disable no-console -- pipeline 轮询失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import {
  generatorResponseData,
  pipelineStartData,
} from "../utils/generatorProgress";
import { showToast } from "../utils/toast";

export function createGeneratorPipelineStatus({
  pipelineId,
  pipelineStatus,
  pipelineNextActions,
  pipelineActionResult,
  isGenerating,
  isPaused,
  addLog,
  applyProgressState,
  syncTaskRunningState,
  maxPollFailures = 5,
}) {
  let pipelinePollInterval = null;
  let pipelinePollFailures = 0;

  function stopPipelinePolling() {
    if (pipelinePollInterval) {
      clearInterval(pipelinePollInterval);
      pipelinePollInterval = null;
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

  function finishPipeline(message, type) {
    isGenerating.value = false;
    isPaused.value = false;
    stopPipelinePolling();
    addLog(message, type);
    logPipelineNextActions(pipelineNextActions.value);
  }

  function applyPipelineStatus(data) {
    pipelineStatus.value = data;
    pipelineNextActions.value = data.next_actions || [];

    const progress = data.generation_progress;
    if (progress) {
      applyProgressState(progress, { syncTaskId: true });
      syncTaskRunningState(progress.status);
    }

    if (data.status === "completed") {
      finishPipeline("🎉 一键全流程生成完成", "success");
    } else if (data.status === "completed_with_issues") {
      finishPipeline(
        "⚠️ 一键全流程完成，但存在失败章节或待处理事项",
        "warning",
      );
    } else if (data.status === "failed") {
      finishPipeline(
        "❌ 一键全流程失败: " + (data.error || "未知错误"),
        "error",
      );
    } else if (data.status === "cancelled") {
      finishPipeline("⚠️ 一键全流程已取消", "warning");
    }
  }

  async function fetchPipelineStatus(id = pipelineId.value) {
    if (!id) return null;
    const res = await axios.get(`/generator/pipeline/${id}`);
    const data = generatorResponseData(res.data);
    applyPipelineStatus(data);
    return data;
  }

  function pollPipelineStatus() {
    if (!pipelineId.value) return;
    pipelinePollFailures = 0;
    stopPipelinePolling();
    pipelinePollInterval = setInterval(async () => {
      try {
        await fetchPipelineStatus();
        pipelinePollFailures = 0;
      } catch (error) {
        pipelinePollFailures++;
        console.error("获取全流程状态失败:", error);
        if (pipelinePollFailures >= maxPollFailures) {
          stopPipelinePolling();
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
      const data = pipelineStartData(res.data);
      pipelineId.value = data.pipeline_id;
      pipelineStatus.value = null;
      pipelineNextActions.value = [];
      addLog(`✅ 全流程已启动: ${data.pipeline_id}`, "success");
      addLog(`小说ID: ${data.novel_id}`, "info");
      pollPipelineStatus();
      return data;
    } catch (error) {
      showToast(
        "一键生成失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
      isGenerating.value = false;
      isPaused.value = false;
    }
  }

  return {
    fetchPipelineStatus,
    pollPipelineStatus,
    oneClickGenerate,
    stopPipelinePolling,
  };
}
