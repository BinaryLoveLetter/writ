/* eslint-disable no-console -- 生成器后续动作失败需要保留本地诊断日志。 */
import axios from "../utils/axios";
import { readableGeneratorError } from "../utils/generatorErrors";
import { showToast } from "../utils/toast";
import {
  downloadTextFile,
  formatExportFilename,
  normalizeActionTarget,
  unwrapResponse,
} from "../utils/generatorView";

export function createGeneratorPipelineActions({
  currentNovelId,
  checkpoints,
  fetchCheckpoints,
  addLog,
  pipelineActionResult,
  pipelineActionRunning,
}) {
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
          const blockers = summary.blockers || 0;
          const warnings = summary.warnings || 0;
          pipelineActionResult.value = {
            action: action.action,
            data: exported,
          };
          addLog(
            `发布检查未通过，已阻止导出：${blockers} 阻断 / ${warnings} 警告`,
            "warning",
          );
          showToast(
            `发布检查未通过，未导出半成品：${blockers} 阻断 / ${warnings} 警告`,
            "warning",
            6000,
          );
          return { ready: false, readiness };
        }

        const exportPayload = exported.export || exported;
        const format =
          new URL(target, "http://localhost").searchParams.get("format") ||
          "txt";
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
        const filename =
          exportPayload.filename || formatExportFilename(id, format);
        const downloaded = downloadTextFile(content, filename, mimeType);
        const characterCount = content.length;
        pipelineActionResult.value = {
          action: action.action,
          data: { ready: true, format, filename, downloaded, characterCount },
        };
        addLog(
          `已准备 ${format.toUpperCase()} 导出：${filename}，约 ${characterCount} 字符${downloaded ? "，已触发下载" : "，浏览器未触发下载"}`,
          downloaded ? "success" : "warning",
        );
        showToast(
          downloaded
            ? `已导出 ${format.toUpperCase()}：${filename}`
            : `已生成 ${format.toUpperCase()} 导出内容，但浏览器未触发下载：${filename}`,
          downloaded ? "success" : "warning",
          5000,
        );
        return { ready: true, format, filename, downloaded, characterCount };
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
      const label = action.description || action.action || "后续动作";
      const message = readableGeneratorError(label, error);
      addLog(message, "error");
      showToast(message, "error", 6000);
      return null;
    } finally {
      pipelineActionRunning.value = "";
    }
  }

  return { runPipelineAction };
}
