/* eslint-disable no-console -- 生成任务控制失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import { readableGeneratorError } from "../utils/generatorErrors";
import { checkpointList, resumeTaskData } from "../utils/generatorProgress";
import { showToast } from "../utils/toast";

export function createGeneratorTaskActions({
  taskId,
  cancelling,
  isGenerating,
  isPaused,
  checkpoints,
  addLog,
  connectWebSocket,
}) {
  async function cancelTask() {
    cancelling.value = true;
    try {
      await axios.post(`/generator/cancel/${taskId.value}`);
      isPaused.value = false;
      addLog("正在取消任务...", "warning");
    } catch (error) {
      console.error("取消失败:", error);
      const message = readableGeneratorError("取消生成任务", error);
      addLog(message, "error");
      showToast(message, "error", 6000);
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
      const message = readableGeneratorError("暂停生成任务", error);
      addLog(message, "error");
      showToast(message, "error", 6000);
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
      const message = readableGeneratorError("继续生成任务", error);
      addLog(message, "error");
      showToast(message, "error", 6000);
    }
  }

  async function fetchCheckpoints() {
    try {
      const res = await axios.get("/generator/checkpoints");
      checkpoints.value = checkpointList(res.data);
    } catch (error) {
      console.error("获取断点失败:", error);
    }
  }

  async function resumeFromCheckpoint(checkpointTaskId) {
    try {
      addLog("正在从断点恢复...", "info");
      const res = await axios.post(`/generator/resume/${checkpointTaskId}`);
      const data = resumeTaskData(res.data);
      taskId.value = data.new_task_id || data.task_id;
      isGenerating.value = true;
      isPaused.value = false;
      addLog(`✅ 已从第 ${data.resumed_from_chapter} 章恢复`, "success");
      connectWebSocket();
      return data;
    } catch (error) {
      const message = readableGeneratorError("断点续传", error);
      addLog(message, "error");
      showToast(message, "error", 6000);
      return null;
    }
  }

  return {
    cancelTask,
    pauseTask,
    continueTask,
    fetchCheckpoints,
    resumeFromCheckpoint,
  };
}
