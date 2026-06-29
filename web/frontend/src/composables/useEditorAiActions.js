import axios from "../utils/axios";
import {
  consistencyIssues,
  consistencyQuality,
  continuationSuggestion,
  directorExpandPayload,
  directorResultFromResponse,
  expandSelectionPayload,
  expansionDataFromResponse,
  generatedChapterContent,
  selfCheckPayload,
  selfCheckResultText,
  summaryText,
} from "../utils/editorAiActions";
import { showToast } from "../utils/toast";

export function useEditorAiActions({
  novelId,
  currentChapterId,
  currentChapter,
  chapterTitle,
  chapterList,
  content,
  outlineText,
  selectedRefIds,
  aiResult,
  aiLoading,
  qualityReport,
  directorInput,
  directorType,
  directorResult,
  novelStore,
  presetStore,
  confirm,
}) {
  async function generateChapter() {
    if (!novelId.value) {
      showToast("未指定小说", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const genre = novelStore.currentNovel?.genre || "";
      let worldSetting = "";
      try {
        const wsData = await presetStore.fetchWorldSettings(genre);
        worldSetting = wsData.template || "";
      } catch {
        showToast("世界观预设加载失败，将使用默认设置", "info");
      }

      const res = await axios.post("/ai/generate-chapter", {
        novel_id: novelId.value,
        chapter_title:
          chapterTitle.value || `第${chapterList.value.length + 1}章`,
        chapter_number: currentChapter.value
          ? currentChapter.value.chapter_number
          : chapterList.value.length + 1,
        outline: outlineText.value || "",
        previous_chapter: content.value ? content.value.slice(-2000) : "",
        genre: genre,
        world_setting: worldSetting,
        characters_info: "",
        reference_ids:
          selectedRefIds.value.length > 0 ? selectedRefIds.value : undefined,
      });
      aiResult.value = generatedChapterContent(res.data);
      showToast("章节生成成功！", "success");
    } catch (error) {
      console.error("生成失败:", error);
      showToast("生成失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function suggestContinuation() {
    if (!content.value) {
      showToast("请先输入一些内容", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/suggest-continuation", {
        text: content.value,
        style: "continue",
      });
      aiResult.value = continuationSuggestion(res.data);
      showToast("续写建议已生成", "success");
    } catch {
      showToast("生成失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function checkConsistency() {
    if (!content.value) {
      showToast("请先输入内容", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/check-consistency", {
        chapter_content: content.value,
      });
      aiResult.value = consistencyIssues(res.data);
      const quality = consistencyQuality(res.data);
      if (quality) {
        qualityReport.value = quality;
      }
      showToast("一致性检查完成", "success");
    } catch {
      showToast("检查失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function directorExpand() {
    if (!directorInput.value.trim()) return;
    aiLoading.value = true;
    directorResult.value = null;
    try {
      const payload = directorExpandPayload({
        input: directorInput.value,
        inputType: directorType.value,
        novelId: novelId.value,
        chapterNumber: currentChapter.value?.chapter_number,
      });
      const res = await axios.post("/generator/director/expand", payload);
      if (res.data.success) {
        directorResult.value = directorResultFromResponse(res.data);
        showToast("导演模式扩展完成", "success");
      }
    } catch (e) {
      console.error("导演模式扩展失败:", e);
      showToast("导演模式扩展失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  function insertDirectorResult() {
    if (!directorResult.value?.expanded_text) return;
    const text = directorResult.value.expanded_text;
    if (content.value) {
      content.value += "\n\n" + text;
    } else {
      content.value = text;
    }
    showToast("已插入编辑器", "success");
  }

  async function summarizeText() {
    if (!content.value) {
      showToast("请先输入内容", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/summarize", {
        text: content.value,
        summary_type: "plot",
      });
      aiResult.value = summaryText(res.data);
      showToast("总结生成成功", "success");
    } catch {
      showToast("总结失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function expandSelection(expandType) {
    const textarea = document.querySelector(".editor-textarea");
    const selectedText = textarea
      ? textarea.value.substring(textarea.selectionStart, textarea.selectionEnd)
      : "";

    if (!selectedText.trim()) {
      showToast("请先在编辑器中选中要扩写的文本", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const res = await axios.post(
        "/chapters/ai-expand",
        expandSelectionPayload(novelId.value, selectedText, expandType),
      );
      const data = expansionDataFromResponse(res.data);
      aiResult.value = data.expanded_text || "";
      showToast(
        `扩写成功（${data.original_length}→${data.expanded_length}字）`,
        "success",
      );
    } catch (error) {
      showToast(
        "扩写失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      aiLoading.value = false;
    }
  }

  async function selfCheckChapter() {
    if (!content.value.trim()) {
      showToast("请先输入章节内容", "warning");
      return;
    }

    aiLoading.value = true;
    try {
      const res = await axios.post(
        "/ai/self-check",
        selfCheckPayload({
          content: content.value,
          chapterNumber: currentChapter.value?.chapter_number,
          genre: novelStore.currentNovel?.genre,
          novelId: novelId.value,
          chapterId: currentChapterId.value,
        }),
      );
      const data = expansionDataFromResponse(res.data);
      const resultText = selfCheckResultText(data);

      aiResult.value = resultText;
      showToast(data.saved ? "自检完成并已保存" : "自检完成", "success");
    } catch (error) {
      showToast(
        "自检失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      aiLoading.value = false;
    }
  }

  function applyAIResult() {
    content.value += "\n\n" + aiResult.value;
    aiResult.value = "";
    showToast("已追加到编辑器", "success");
  }

  async function replaceWithAIResult() {
    const ok = await confirm(
      "确定要用AI结果替换编辑器全部内容吗？此操作不可撤销！",
      { title: "替换内容", type: "danger" },
    );
    if (!ok) return;
    content.value = aiResult.value;
    aiResult.value = "";
    showToast("已替换编辑器内容", "success");
  }

  return {
    generateChapter,
    suggestContinuation,
    checkConsistency,
    directorExpand,
    insertDirectorResult,
    summarizeText,
    expandSelection,
    selfCheckChapter,
    applyAIResult,
    replaceWithAIResult,
  };
}
