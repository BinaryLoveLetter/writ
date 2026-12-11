import { computed, ref } from "vue";
import axios from "../utils/axios";
import { useEditorContextGuard } from "./useEditorContextGuard";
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
  referenceMode,
  saveReferenceSettings,
  aiResult,
  aiResultMeta = ref(null),
  aiLoading,
  qualityReport,
  directorInput,
  directorType,
  directorResult,
  novelStore,
  presetStore,
  confirm,
  saveContent,
  editorContext: sharedEditorContext,
}) {
  const editorContext =
    sharedEditorContext ||
    useEditorContextGuard({
      novelId,
      currentChapterId,
      currentChapter,
      content,
      chapterTitle,
    });
  const aiApplying = ref(false);
  const directorContext = ref(null);
  const aiResultStale = computed(
    () =>
      Boolean(aiResult.value) &&
      !editorContext.isCurrent(aiResultMeta.value?.context),
  );
  const aiResultSource = computed(() => {
    const meta = aiResultMeta.value;
    if (!meta) return "";
    const chapter = meta.context.title || `第${meta.context.chapterNumber}章`;
    return `${chapter} · ${meta.source}`;
  });

  function publishResult(text, context, source) {
    return editorContext.publishCandidate(
      aiResult,
      aiResultMeta,
      text,
      context,
      source,
    );
  }

  async function generateChapter() {
    if (aiLoading.value || aiApplying.value) return;
    if (!novelId.value) {
      showToast("未指定小说", "warning");
      return;
    }
    if (novelStore.currentNovel?.id !== novelId.value) {
      showToast("小说尚未加载完成，请稍后再生成", "warning");
      return;
    }
    const requestContext = editorContext.capture();
    const targetNovelId = requestContext.novelId;
    const isCurrentChapter = () =>
      editorContext.isCurrent(requestContext) &&
      novelStore.currentNovel?.id === targetNovelId;

    aiLoading.value = true;
    try {
      if (!(await saveReferenceSettings())) return;
      if (!isCurrentChapter()) return;
      const referenceOptions = {
        reference_mode: referenceMode.value,
        reference_ids:
          referenceMode.value === "manual" ? [...selectedRefIds.value] : [],
      };
      const genre = novelStore.currentNovel?.genre || "";
      let worldSetting = "";
      try {
        const wsData = await presetStore.fetchWorldSettings(genre);
        worldSetting = wsData.template || "";
      } catch {
        showToast("世界观预设加载失败，将使用默认设置", "info");
      }
      if (!isCurrentChapter()) return;

      const res = await axios.post("/ai/generate-chapter", {
        novel_id: targetNovelId,
        chapter_title:
          requestContext.title || `第${chapterList.value.length + 1}章`,
        chapter_number:
          requestContext.chapterNumber || chapterList.value.length + 1,
        outline: outlineText.value || "",
        previous_chapter: requestContext.content.slice(-2000),
        genre: genre,
        world_setting: worldSetting,
        characters_info: "",
        auto_save: false,
        ...referenceOptions,
      });
      if (!isCurrentChapter()) return;
      publishResult(
        generatedChapterContent(res.data),
        requestContext,
        "章节生成",
      );
      showToast("候选稿已生成，尚未替换或保存正文", "success");
    } catch (error) {
      console.error("生成失败:", error);
      showToast("生成失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function suggestContinuation() {
    if (aiLoading.value || aiApplying.value) return;
    if (!content.value) {
      showToast("请先输入一些内容", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/suggest-continuation", {
        text: requestContext.content,
        style: "continue",
      });
      if (
        !publishResult(
          continuationSuggestion(res.data),
          requestContext,
          "续写建议",
        )
      ) {
        return;
      }
      showToast("续写建议已生成", "success");
    } catch {
      showToast("生成失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function checkConsistency() {
    if (aiLoading.value || aiApplying.value) return;
    if (!content.value) {
      showToast("请先输入内容", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/check-consistency", {
        chapter_content: requestContext.content,
      });
      if (
        !publishResult(
          consistencyIssues(res.data),
          requestContext,
          "一致性检查",
        )
      ) {
        return;
      }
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

  async function requestRevisionFromQuality(target = {}) {
    if (aiLoading.value || aiApplying.value) return;
    const requestContext = editorContext.capture();
    const chapterNumber = Number(
      target.chapter_number || requestContext.chapterNumber || 0,
    );
    if (!requestContext.novelId || !chapterNumber) return;
    aiLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/self-check-queue/${requestContext.novelId}/revision-draft`,
        {
          chapter_number: chapterNumber,
          confirm_llm: true,
        },
      );
      const data = res.data?.data || {};
      if (
        !publishResult(data.draft_content || "", requestContext, "质量修订草稿")
      ) {
        return;
      }
      showToast("质量修订草稿已生成，尚未覆盖正文", "success");
    } catch {
      showToast("质量修订草稿生成失败，请先完成低分自检", "warning");
    } finally {
      aiLoading.value = false;
    }
  }

  async function directorExpand() {
    if (aiLoading.value || aiApplying.value) return;
    if (!directorInput.value.trim()) return;
    const requestContext = editorContext.capture();
    aiLoading.value = true;
    directorResult.value = null;
    directorContext.value = null;
    try {
      const payload = directorExpandPayload({
        input: directorInput.value,
        inputType: directorType.value,
        novelId: requestContext.novelId,
        chapterNumber: requestContext.chapterNumber,
      });
      const res = await axios.post("/generator/director/expand", payload);
      if (!editorContext.isCurrent(requestContext)) return;
      if (res.data.success) {
        directorResult.value = directorResultFromResponse(res.data);
        directorContext.value = requestContext;
        showToast("导演模式扩展完成", "success");
      }
    } catch (e) {
      console.error("导演模式扩展失败:", e);
      showToast("导演模式扩展失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function insertDirectorResult() {
    if (aiApplying.value || aiLoading.value) return;
    if (!directorResult.value?.expanded_text) return;
    if (!editorContext.isCurrent(directorContext.value)) {
      showToast("章节或正文已变化，请重新生成导演候选稿", "warning");
      return;
    }
    const text = directorResult.value.expanded_text;
    aiApplying.value = true;
    try {
      const saved = await saveContent({
        content: content.value ? `${content.value}\n\n${text}` : text,
        applyToEditor: true,
      });
      if (saved) {
        directorResult.value = null;
        directorContext.value = null;
        showToast("导演候选稿已追加并保存", "success");
      }
    } finally {
      aiApplying.value = false;
    }
  }

  async function summarizeText() {
    if (aiLoading.value || aiApplying.value) return;
    if (!content.value) {
      showToast("请先输入内容", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post("/ai/summarize", {
        text: requestContext.content,
        summary_type: "plot",
      });
      if (!publishResult(summaryText(res.data), requestContext, "文本总结"))
        return;
      showToast("总结生成成功", "success");
    } catch {
      showToast("总结失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function expandSelection(expandType) {
    if (aiLoading.value || aiApplying.value) return;
    const textarea = document.querySelector(".editor-textarea");
    const selectedText = textarea
      ? textarea.value.substring(textarea.selectionStart, textarea.selectionEnd)
      : "";

    if (!selectedText.trim()) {
      showToast("请先在编辑器中选中要扩写的文本", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post(
        "/chapters/ai-expand",
        expandSelectionPayload(
          requestContext.novelId,
          selectedText,
          expandType,
        ),
      );
      const data = expansionDataFromResponse(res.data);
      if (
        !publishResult(data.expanded_text || "", requestContext, "选区扩写")
      ) {
        return;
      }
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
    if (aiLoading.value || aiApplying.value) return;
    if (!content.value.trim()) {
      showToast("请先输入章节内容", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post(
        "/ai/self-check",
        selfCheckPayload({
          content: requestContext.content,
          chapterNumber: requestContext.chapterNumber,
          genre: novelStore.currentNovel?.genre,
          novelId: requestContext.novelId,
          chapterId: requestContext.chapterId,
        }),
      );
      const data = expansionDataFromResponse(res.data);
      const resultText = selfCheckResultText(data);

      if (!publishResult(resultText, requestContext, "章节自检")) return;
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

  async function applyCandidate(replace) {
    if (aiApplying.value || aiLoading.value || !aiResult.value) return false;
    const candidate = aiResult.value;
    const metadata = aiResultMeta.value;
    const isCurrentCandidate = () =>
      aiResult.value === candidate &&
      aiResultMeta.value === metadata &&
      editorContext.isCurrent(metadata?.context);
    if (!isCurrentCandidate()) {
      showToast("章节或正文已变化，候选稿未应用，请重新生成", "warning");
      return false;
    }
    aiApplying.value = true;
    try {
      if (replace) {
        const ok = await confirm(
          "确定用这份候选稿替换本章正文并保存吗？系统会保留旧稿快照。",
          { title: "替换并保存", type: "warning" },
        );
        if (!ok) return false;
      }
      if (!isCurrentCandidate()) {
        showToast("章节或正文已变化，候选稿未应用，请重新生成", "warning");
        return false;
      }
      const nextContent = replace
        ? candidate
        : [content.value, candidate].filter(Boolean).join("\n\n");
      const saved = await saveContent({
        content: nextContent,
        applyToEditor: true,
      });
      if (
        saved &&
        editorContext.isSameChapter(metadata.context) &&
        aiResult.value === candidate &&
        aiResultMeta.value === metadata
      ) {
        aiResult.value = "";
        aiResultMeta.value = null;
        showToast(
          replace ? "候选稿已替换并保存" : "候选稿已追加并保存",
          "success",
        );
      }
      return saved;
    } finally {
      aiApplying.value = false;
    }
  }

  function applyAIResult() {
    return applyCandidate(false);
  }

  function replaceWithAIResult() {
    return applyCandidate(true);
  }

  return {
    generateChapter,
    suggestContinuation,
    checkConsistency,
    directorExpand,
    requestRevisionFromQuality,
    insertDirectorResult,
    summarizeText,
    expandSelection,
    selfCheckChapter,
    applyAIResult,
    replaceWithAIResult,
    aiApplying,
    aiResultStale,
    aiResultSource,
  };
}
