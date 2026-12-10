import { ref } from "vue";
import axios from "../utils/axios";
import { outlineTextForChapterFromResponse } from "../utils/novelChapterOutlines";
import { showToast } from "../utils/toast";
import { useEditorContextGuard } from "./useEditorContextGuard";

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
  const contentVersion = ref("");
  const saveError = ref("");
  const saveMessage = ref("");
  const saveWarning = ref("");
  const saveConflict = ref(false);
  const editorContext = useEditorContextGuard({
    novelId,
    currentChapterId,
    currentChapter,
    content,
    chapterTitle,
  });

  let autoSaveTimer = null;
  let skipAutoSave = false;
  let loadVersion = 0;
  let chapterLoadVersion = 0;
  let savedBaseline = null;
  let saveQueue = Promise.resolve();

  async function loadEditorData() {
    loadVersion++;
    chapterLoadVersion++;
    contentVersion.value = "";
    editorContext.invalidate();
    clearAutoSaveTimer();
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
    const myChapterLoadVersion = ++chapterLoadVersion;
    const targetNovelId = novelId.value;
    editorContext.invalidate();
    clearAutoSaveTimer();
    skipAutoSave = true;
    contentVersion.value = "";
    try {
      const ch = await chapterStore.fetchChapterDetail(chapterId);
      if (
        myChapterLoadVersion !== chapterLoadVersion ||
        novelId.value !== targetNovelId ||
        (version !== undefined && version !== loadVersion)
      ) {
        return;
      }
      currentChapter.value = ch;
      currentChapterId.value = ch.id;
      contentVersion.value = ch.content_version || "";
      savedBaseline = { title: ch.title || "", content: ch.content || "" };
      chapterTitle.value = ch.title || "";
      content.value = ch.content || "";
      saveStatus.value = "saved";
      saveError.value = "";
      saveMessage.value = "";
      saveWarning.value = "";
      saveConflict.value = false;
    } catch (error) {
      if (
        myChapterLoadVersion !== chapterLoadVersion ||
        novelId.value !== targetNovelId ||
        (version !== undefined && version !== loadVersion)
      ) {
        return;
      }
      console.error("加载章节内容失败:", error);
      showToast("加载章节内容失败", "error");
    } finally {
      if (myChapterLoadVersion === chapterLoadVersion) {
        skipAutoSave = false;
      }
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
    await loadChapterContent(ch.id);
    await loadOutlineForChapter(ch.chapter_number);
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

  function hasUnsavedChanges() {
    return (
      !savedBaseline ||
      content.value !== savedBaseline.content ||
      chapterTitle.value !== savedBaseline.title
    );
  }

  function saveContent(options = {}) {
    clearAutoSaveTimer();
    const context = editorContext.capture();
    const request = {
      context,
      loadVersion: chapterLoadVersion,
      versionReady: Boolean(contentVersion.value) && !skipAutoSave,
      chapterId: context.chapterId,
      title: chapterTitle.value,
      content:
        typeof options?.content === "string" ? options.content : content.value,
      applyToEditor: options?.applyToEditor === true,
    };
    const pending = saveQueue.then(() => persistContent(request));
    saveQueue = pending.catch(() => false);
    return pending;
  }

  async function persistContent(request) {
    const isCurrentChapter = () =>
      editorContext.isSameChapter(request.context) &&
      request.loadVersion === chapterLoadVersion;
    if (!isCurrentChapter()) return false;
    if (!request.chapterId) {
      showToast("没有正在编辑的章节", "warning");
      return false;
    }
    if (request.applyToEditor && !editorContext.isCurrent(request.context)) {
      showToast("章节或正文已变化，候选稿未应用，请重新生成", "warning");
      return false;
    }
    if (saveConflict.value) return false;
    if (!request.versionReady || !contentVersion.value) {
      saveStatus.value = hasUnsavedChanges() ? "unsaved" : "saved";
      saveError.value =
        "缺少正文版本，当前输入已保留；请重新加载章节核对后再保存。";
      return false;
    }
    if (
      request.content === savedBaseline?.content &&
      request.title === savedBaseline?.title
    ) {
      saveStatus.value = hasUnsavedChanges() ? "unsaved" : "saved";
      return true;
    }

    saveStatus.value = "saving";
    saveError.value = "";
    saveMessage.value = "";
    saveWarning.value = "";
    try {
      const result = await chapterStore.updateChapter(request.chapterId, {
        title: request.title,
        content: request.content,
        word_count: request.content.length,
        expected_content_version: contentVersion.value,
      });
      if (!isCurrentChapter()) return false;
      if (!result?.content_version) {
        saveConflict.value = true;
        saveStatus.value = "unsaved";
        saveError.value =
          "服务器未返回新的正文版本，保存结果待核对；当前输入已保留，自动保存已暂停。";
        return false;
      }

      const canApplyToEditor = editorContext.isCurrent(request.context);
      savedBaseline = { title: request.title, content: request.content };
      contentVersion.value = result.content_version;
      currentChapter.value = {
        ...currentChapter.value,
        ...savedBaseline,
        word_count: request.content.length,
        content_version: result.content_version,
      };
      if (request.applyToEditor && canApplyToEditor) {
        content.value = request.content;
      }
      saveStatus.value = hasUnsavedChanges() ? "unsaved" : "saved";
      saveMessage.value = result.snapshot_created
        ? "已保存，旧稿快照已保留。"
        : "正文已保存。";
      if (saveStatus.value === "unsaved") {
        saveMessage.value += "当前输入仍有未保存的更改。";
      }
      saveWarning.value = result.post_save_warning || "";

      const idx = chapterList.value.findIndex(
        (c) => c.id === request.chapterId,
      );
      if (idx !== -1) {
        chapterList.value[idx] = {
          ...chapterList.value[idx],
          title: request.title,
          word_count: request.content.length,
          content_version: result.content_version,
        };
      }
      return true;
    } catch (error) {
      if (!isCurrentChapter()) return false;
      console.error("保存失败:", error);
      saveStatus.value = "unsaved";
      const detail = error.response?.data?.detail;
      if (
        error.response?.status === 409 &&
        detail?.code === "chapter_version_conflict"
      ) {
        saveConflict.value = true;
        clearAutoSaveTimer();
        saveError.value =
          "保存冲突：章节已被其他页面修改。本地输入与候选稿已保留，未覆盖服务器正文；自动保存已暂停，请核对两个版本。";
      } else {
        saveError.value = "正文保存失败，本地输入与候选稿已保留，请重试。";
      }
      showToast(saveError.value, "error");
      return false;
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
        content_version: chapterData.content_version || "",
      };
      chapterList.value.push(newChapter);
      await switchChapter(newChapter);
      showToast("新章节已创建", "success");
    } catch (error) {
      console.error("创建章节失败:", error);
      showToast("创建章节失败", "error");
    }
  }

  function scheduleAutoSave() {
    if (!currentChapterId.value) return;
    if (skipAutoSave) return;
    if (!hasUnsavedChanges()) {
      if (saveStatus.value !== "saving") saveStatus.value = "saved";
      clearAutoSaveTimer();
      return;
    }
    saveStatus.value = "unsaved";
    saveMessage.value = "";
    clearAutoSaveTimer();
    if (saveConflict.value || !contentVersion.value) return;
    autoSaveTimer = setTimeout(() => {
      saveContent();
    }, 3000);
  }

  function clearAutoSaveTimer() {
    if (autoSaveTimer) clearTimeout(autoSaveTimer);
    autoSaveTimer = null;
  }

  return {
    novelId,
    currentChapterId,
    currentChapter,
    chapterList,
    saveStatus,
    contentVersion,
    saveError,
    saveMessage,
    saveWarning,
    saveConflict,
    editorContext,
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
