/* eslint-disable no-console -- 生成任务启动失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import {
  generatorStartData,
  generatorStartPayload,
} from "../utils/generatorActions";
import { isGeneratorConfigValid } from "../utils/generatorConfig";
import { readableGeneratorError } from "../utils/generatorErrors";
import { showToast } from "../utils/toast";

export function createGeneratorStartActions({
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
  ensureStartReadiness = null,
}) {
  function buildStartPayload(runConfig = null) {
    const effectiveConfig = runConfig
      ? {
          ...config.value,
          ...runConfig,
          start_chapter: runConfig.start_chapter || 1,
          total_chapters: runConfig.total_chapters || runConfig.end_chapter,
          checkpoint_interval:
            runConfig.checkpoint_interval || config.value.checkpoint_interval,
          sequential_generation: runConfig.sequential_generation ?? true,
          long_serial_mode: runConfig.long_serial_mode ?? config.value.long_serial_mode,
        }
      : config.value;
    const effectiveVolumes = runConfig?.volumes || volumeList.value;
    const effectiveScale = runConfig?.scale || selectedScale.value;
    return generatorStartPayload({
      novelId: currentNovelId(),
      config: effectiveConfig,
      selectedScale: effectiveScale,
      volumes: effectiveVolumes,
    });
  }

  function blockStart(message) {
    addLog(message, "warning");
    showToast(message, "warning", 5000);
    return false;
  }

  function canStartGeneration() {
    if (isGenerating.value) {
      return blockStart(
        "已有生成任务正在运行，请先等待完成或暂停/取消当前任务。",
      );
    }
    if (!currentNovelId()) {
      return blockStart("缺少小说 ID，无法启动全书生成。");
    }
    if (!isGeneratorConfigValid(config.value)) {
      const maxChapters = config.value.long_serial_mode ? 5000 : 1000;
      return blockStart(
        `生成配置无效：章节数需为 1-${maxChapters}，单章字数需为 1000-10000，单章超时需为 60-3600 秒。`,
      );
    }
    return true;
  }

  async function startGeneration(runConfig = null) {
    if (!canStartGeneration()) return false;
    if (ensureStartReadiness) {
      const readinessAllowed = await ensureStartReadiness();
      if (!readinessAllowed) return false;
    }

    try {
      isGenerating.value = true;
      pipelineNextActions.value = [];
      pipelineActionResult.value = null;
      addLog("正在启动生成任务...", "info");

      const response = await axios.post(
        "/generator/start",
        buildStartPayload(runConfig),
      );
      const data = generatorStartData(response);
      taskId.value = data.task_id;
      isPaused.value = false;
      addLog(`✅ 任务已启动: ${taskId.value}`, "success");
      addLog(data.message, "info");
      addLog(`生成模式: ${data.generation_mode}`, "info");
      connectWebSocket();
      return true;
    } catch (error) {
      console.error("启动生成失败:", error);
      const message = readableGeneratorError("启动生成", error);
      addLog(message, "error");
      showToast(message, "error", 6000);
      isGenerating.value = false;
      isPaused.value = false;
      return false;
    }
  }

  return { startGeneration };
}
