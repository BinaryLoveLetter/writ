/* eslint-disable no-console */
import { ref } from "vue";
import axios from "../utils/axios";
import { outlineTextForChapterFromResponse } from "../utils/novelChapterOutlines";
import { showToast } from "../utils/toast";

export function useEditorChapterSession({
  route,
  router,
  chapterStore,
  novelStore,
  confirm,
  content,
  chapterTitle,
  outlineText,
  resetAIPanelState,
  loadAvailableRefs,
}) {
  const novelId = ref("");
  const currentChapterId = ref("");
  const currentChapter = ref(null);
  const chapterList = ref([]);
  const saveStatus = ref("saved");

  let autoSaveTimer = null;
  let skipAutoSave = false;
  let loadVersion = 0;

  async function loadEditorData() {
    loadVersion++;
    const myVersion = loadVersion;
    novelId.value = route.query.novel_id || "";
    currentChapterId.value = route.query.chapter_id || "";

    if (!novelId.value) return;

    try {
      if (
        !novelStore.currentNovel ||
        novelStore.currentNovel.id !== novelId.value
      ) {
        await novelStore.fetchNovelById(novelId.value);
      }

      if (myVersion !== loadVersion) return;

      const chapters = await chapterStore.fetchChapters(novelId.value);
      if (myVersion !== loadVersion) return;

      chapterList.value = chapters;

      if (currentChapterId.value) {
        await loadChapterContent(currentChapterId.value, myVersion);
      } else if (chapters.length > 0) {
        await loadChapterContent(chapters[0].id, myVersion);
      }
    } catch (error) {
      if (myVersion !== loadVersion) return;
      console.error("加载章节数据失败:", error);
      showToast("加载章节数据失败", "error");
    }

    loadAvailableRefs();
  }

  async function loadChapterContent(chapterId, version) {
    skipAutoSave = true;
    try {
      const ch = await chapterStore.fetchChapterDetail(chapterId);
      if (version !== undefined && version !== loadVersion) return;
      currentChapter.value = ch;
      currentChapterId.value = ch.id;
      chapterTitle.value = ch.title || "";
      content.value = ch.content || "";
      saveStatus.value = "saved";
    } catch (error) {
      if (version !== undefined && version !== loadVersion) return;
      console.error("加载章节内容失败:", error);
      showToast("加载章节内容失败", "error");
    } finally {
      setTimeout(() => {
        skipAutoSave = false;
      }, 500);
    }
  }

  async function switchChapter(ch) {
    if (saveStatus.value === "unsaved") {
      const ok = await confirm("当前章节有未保存的更改，确定要切换吗？", {
        title: "切换章节",
        type: "warning",
      });
      if (!ok) {
        return;
      }
    }
    router.replace({
      path: "/editor",
      query: { novel_id: novelId.value, chapter_id: ch.id },
    });
    resetAIPanelState();
    loadChapterContent(ch.id);
    loadOutlineForChapter(ch.chapter_number);
  }

  async function loadOutlineForChapter(chapterNumber) {
    if (!novelId.value || !chapterNumber) {
      outlineText.value = "";
      return;
    }
    try {
      const res = await axios.get(`/chapters/outlines/${novelId.value}`);
      outlineText.value = outlineTextForChapterFromResponse(
        res.data,
        chapterNumber,
      );
    } catch {
      outlineText.value = "";
    }
  }

  async function saveContent() {
    if (!currentChapterId.value) {
      showToast("没有正在编辑的章节", "warning");
      return;
    }

    saveStatus.value = "saving";
    try {
      await chapterStore.updateChapter(currentChapterId.value, {
        title: chapterTitle.value,
        content: content.value,
        word_count: content.value.length,
      });
      saveStatus.value = "saved";

      const idx = chapterList.value.findIndex(
        (c) => c.id === currentChapterId.value,
      );
      if (idx !== -1) {
        chapterList.value[idx].title = chapterTitle.value;
        chapterList.value[idx].word_count = content.value.length;
      }
    } catch (error) {
      console.error("保存失败:", error);
      saveStatus.value = "unsaved";
      showToast("保存失败", "error");
    }
  }

  async function createNewChapter() {
    if (!novelId.value) {
      showToast("未指定小说", "warning");
      return;
    }

    const nextNum = chapterList.value.length + 1;
    const title = `第${nextNum}章`;

    try {
      const newCh = await chapterStore.createChapter({
        novel_id: novelId.value,
        chapter_number: nextNum,
        title: title,
        content: "",
        word_count: 0,
      });
      const chapterData = newCh.data || newCh;
      const newChapter = {
        id: chapterData.chapter_id || chapterData.id,
        chapter_number: nextNum,
        title: title,
        novel_id: novelId.value,
        word_count: 0,
      };
      chapterList.value.push(newChapter);
      switchChapter(newChapter);
      showToast("新章节已创建", "success");
    } catch (error) {
      console.error("创建章节失败:", error);
      showToast("创建章节失败", "error");
    }
  }

  function scheduleAutoSave() {
    if (!currentChapterId.value) return;
    if (skipAutoSave) return;
    saveStatus.value = "unsaved";
    if (autoSaveTimer) clearTimeout(autoSaveTimer);
    autoSaveTimer = setTimeout(() => {
      saveContent();
    }, 3000);
  }

  function clearAutoSaveTimer() {
    if (autoSaveTimer) clearTimeout(autoSaveTimer);
  }

  return {
    novelId,
    currentChapterId,
    currentChapter,
    chapterList,
    saveStatus,
    loadEditorData,
    loadChapterContent,
    switchChapter,
    loadOutlineForChapter,
    saveContent,
    createNewChapter,
    scheduleAutoSave,
    clearAutoSaveTimer,
  };
}
