import { ref } from "vue";
import axios from "../utils/axios";
import {
  chapterCreatePayload,
  exportContent,
  exportFileMeta,
  exportResponseData,
  generatedChapterContentFromResponse,
  generatedChapterPayload,
  nextChapterNumber,
} from "../utils/novelGenerationExport";
import { showToast } from "../utils/toast";

export function useNovelGenerationExport({
  novelId,
  novel,
  chapters,
  characters,
  chapterStore,
  presetStore,
  confirm,
  enterEditor,
  loadNovelDetail,
}) {
  const generatingChapter = ref(false);
  const exportingNovel = ref(false);

  async function generateNextChapter() {
    const ok = await confirm("确定要使用AI生成下一章吗？这将消耗API额度。", {
      title: "AI生成",
      type: "info",
    });
    if (!ok) {
      return;
    }

    generatingChapter.value = true;
    try {
      const nextNum = nextChapterNumber(chapters.value);
      const genre = novel.value?.genre || "";

      let worldSetting = "";
      try {
        const wsData = await presetStore.fetchWorldSettings(genre);
        worldSetting = wsData.template || "";
      } catch {
        showToast("世界观预设加载失败，将使用默认设置", "info");
      }

      const response = await axios.post(
        "/ai/generate-chapter",
        generatedChapterPayload({
          novelId: novelId.value,
          chapterNumber: nextNum,
          genre,
          worldSetting,
          characters: characters.value,
        }),
      );

      const generatedContent = generatedChapterContentFromResponse(
        response.data,
      );

      if (generatedContent) {
        await chapterStore.createChapter(
          chapterCreatePayload({
            novelId: novelId.value,
            chapterNumber: nextNum,
            content: generatedContent,
          }),
        );
        showToast(`第${nextNum}章生成并保存成功！`, "success");
      } else {
        showToast("生成成功但内容为空", "warning");
      }

      await loadNovelDetail();

      if (
        await confirm("章节已生成，是否立即查看？", {
          title: "查看章节",
          confirmText: "立即查看",
          cancelText: "稍后",
        })
      ) {
        enterEditor();
      }
    } catch (error) {
      console.error("生成章节失败:", error);
      showToast(
        "生成失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      generatingChapter.value = false;
    }
  }

  async function exportNovel(format = "txt") {
    exportingNovel.value = true;
    try {
      showToast("正在导出...", "info");
      const res = await axios.get(`/chapters/export/${novelId.value}`, {
        params: { format },
      });

      const data = exportResponseData(res.data);
      const content = exportContent(data);
      const { filename, mimeType } = exportFileMeta(novel.value.title, format);

      const blob = new Blob([content], { type: mimeType + ";charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);

      showToast(`已导出为 ${format.toUpperCase()} 格式`, "success");
    } catch (error) {
      console.error("导出失败:", error);
      showToast(
        "导出失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      exportingNovel.value = false;
    }
  }

  return {
    generatingChapter,
    exportingNovel,
    generateNextChapter,
    exportNovel,
  };
}
