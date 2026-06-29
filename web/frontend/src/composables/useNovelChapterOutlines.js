import { computed, ref } from "vue";
import axios from "../utils/axios";
import {
  newChapterPayload,
  newOutlineRow,
  outlineSavePayload,
  outlinesFromResponse,
} from "../utils/novelChapterOutlines";
import { showToast } from "../utils/toast";

export function useNovelChapterOutlines({
  novelId,
  router,
  chapters,
  chapterStore,
  confirm,
  loadNovelDetail,
}) {
  const chapterDisplayCount = ref(20);
  const activeTab = ref("chapters");
  const outlines = ref([]);

  const displayedChapters = computed(() =>
    chapters.value.slice(0, chapterDisplayCount.value),
  );

  function openChapter(chapter) {
    router.push({
      path: "/editor",
      query: {
        novel_id: novelId.value,
        chapter_id: chapter.id,
      },
    });
  }

  function openChapterByNumber(chapterNumber) {
    const found = chapters.value.find(
      (ch) => Number(ch.chapter_number) === Number(chapterNumber),
    );
    if (found) {
      openChapter(found);
      return;
    }
    router.push({
      path: "/editor",
      query: { novel_id: novelId.value },
    });
  }

  function editChapter(chapter) {
    openChapter(chapter);
  }

  async function createNewChapter() {
    try {
      const res = await axios.post(
        "/chapters/",
        newChapterPayload({
          novelId: novelId.value,
          chapters: chapters.value,
        }),
      );
      if (res.data.success) {
        showToast("新章节已创建", "success");
        await loadNovelDetail();
        router.push({
          path: "/editor",
          query: { novel_id: novelId.value },
        });
      }
    } catch (error) {
      showToast(
        "创建章节失败: " + (error.response?.data?.detail || "请重试"),
        "error",
      );
    }
  }

  async function deleteChapter(chapter) {
    const ok = await confirm(`确定要删除"${chapter.title}"吗？`, {
      title: "删除章节",
      type: "danger",
    });
    if (!ok) {
      return;
    }

    try {
      await chapterStore.deleteChapter(chapter.id);
      showToast("章节已删除", "success");
      await loadNovelDetail();
    } catch (error) {
      console.error("删除失败:", error);
      showToast("删除失败", "error");
    }
  }

  async function loadOutlines() {
    if (!novelId.value) return;
    try {
      const res = await axios.get(`/chapters/outlines/${novelId.value}`);
      if (res.data?.success) {
        outlines.value = outlinesFromResponse(res.data);
      }
    } catch (error) {
      console.error("加载大纲失败:", error);
      showToast("加载大纲失败", "warning");
    }
  }

  function addOutlineRow() {
    outlines.value.push(
      newOutlineRow({
        outlines: outlines.value,
        chapters: chapters.value,
      }),
    );
  }

  function updateOutlineField({ outline, field, value }) {
    outline[field] = value;
  }

  async function saveOutline(ol) {
    if (!novelId.value) return;
    try {
      await axios.put(
        `/chapters/outlines/${novelId.value}/${ol.chapter_number}`,
        outlineSavePayload(ol),
      );
      ol.isNew = false;
      showToast("大纲已保存", "success");
      await loadOutlines();
    } catch (error) {
      console.error("保存大纲失败:", error);
      showToast("保存大纲失败", "error");
    }
  }

  async function deleteOutline(ol) {
    const ok = await confirm("确定要删除此大纲吗？", {
      title: "删除大纲",
      type: "danger",
    });
    if (!ok) return;
    try {
      await axios.delete(
        `/chapters/outlines/${novelId.value}/${ol.chapter_number}`,
      );
      showToast("大纲已删除", "success");
      await loadOutlines();
    } catch (error) {
      console.error("删除大纲失败:", error);
      showToast("删除大纲失败", "error");
    }
  }

  return {
    activeTab,
    chapterDisplayCount,
    displayedChapters,
    outlines,
    openChapter,
    openChapterByNumber,
    editChapter,
    createNewChapter,
    deleteChapter,
    loadOutlines,
    addOutlineRow,
    updateOutlineField,
    saveOutline,
    deleteOutline,
  };
}
