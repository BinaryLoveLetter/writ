import { ref } from "vue";
import axios from "../utils/axios";
import { publishResultFromResponse } from "../utils/editorResponseData";
import { showToast } from "../utils/toast";

export function useEditorPublishing(novelId) {
  const publishResult = ref(null);
  const publishLoading = ref(false);

  async function runPublishAction(endpoint, successMessage, errorMessage) {
    if (!novelId.value) return;
    publishLoading.value = true;
    try {
      const res = await axios.post(`/novels/${novelId.value}/${endpoint}`);
      publishResult.value = publishResultFromResponse(res.data);
      showToast(successMessage, "success");
    } catch {
      showToast(errorMessage, "error");
    } finally {
      publishLoading.value = false;
    }
  }

  function exportEpub() {
    return runPublishAction("export-epub", "ePub导出成功", "ePub导出失败");
  }

  function exportPdf() {
    return runPublishAction("export-pdf", "PDF导出成功", "PDF导出失败");
  }

  function generateCoverPrompt() {
    return runPublishAction(
      "generate-cover-prompt",
      "封面Prompt生成成功",
      "封面Prompt生成失败",
    );
  }

  function generateAudiobookScript() {
    return runPublishAction(
      "generate-audiobook-script",
      "有声书脚本生成成功",
      "有声书脚本生成失败",
    );
  }

  return {
    publishResult,
    publishLoading,
    exportEpub,
    exportPdf,
    generateCoverPrompt,
    generateAudiobookScript,
  };
}
