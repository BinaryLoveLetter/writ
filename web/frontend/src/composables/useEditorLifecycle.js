import { onMounted, onUnmounted, watch } from "vue";

export function useEditorLifecycle({
  route,
  router,
  novelId,
  content,
  chapterTitle,
  loadEditorData,
  scheduleAutoSave,
  clearAutoSaveTimer,
  handleWindowKeydown,
  abortStream,
}) {
  function goBack() {
    if (novelId.value) {
      router.push(`/novels/${novelId.value}`);
    } else {
      router.push("/novels");
    }
  }

  watch(
    () => route.query,
    (newVal, oldVal) => {
      if (newVal.novel_id && newVal.novel_id !== oldVal.novel_id) {
        loadEditorData();
      } else if (newVal.chapter_id && newVal.chapter_id !== oldVal.chapter_id) {
        loadEditorData();
      }
    },
  );

  watch([content, chapterTitle], () => {
    scheduleAutoSave();
  });

  onMounted(() => {
    loadEditorData();
    window.addEventListener("keydown", handleWindowKeydown);
  });

  onUnmounted(() => {
    window.removeEventListener("keydown", handleWindowKeydown);
    clearAutoSaveTimer();
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.onvoiceschanged = null;
    }
    abortStream();
  });

  return { goBack };
}
