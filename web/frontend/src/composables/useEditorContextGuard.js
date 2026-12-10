import { ref, watch } from "vue";

export function useEditorContextGuard({
  novelId,
  currentChapterId,
  currentChapter,
  content,
  chapterTitle,
}) {
  const editVersion = ref(0);
  const chapterId = () =>
    currentChapterId?.value || currentChapter?.value?.id || "";

  function invalidate() {
    editVersion.value += 1;
  }

  watch(
    [
      () => novelId.value,
      chapterId,
      () => content.value,
      () => chapterTitle?.value || "",
    ],
    invalidate,
    { flush: "sync" },
  );

  function capture() {
    return {
      novelId: novelId.value,
      chapterId: chapterId(),
      chapterNumber: currentChapter?.value?.chapter_number || 0,
      title: chapterTitle?.value || currentChapter?.value?.title || "",
      content: content.value,
      editVersion: editVersion.value,
    };
  }

  function isSameChapter(context) {
    return Boolean(
      context &&
      context.novelId === novelId.value &&
      context.chapterId === chapterId(),
    );
  }

  function isCurrent(context) {
    return isSameChapter(context) && context.editVersion === editVersion.value;
  }

  function publishCandidate(aiResult, aiResultMeta, text, context, source) {
    if (!isCurrent(context)) return false;
    aiResult.value = text;
    aiResultMeta.value = text ? { context, source } : null;
    return true;
  }

  return { capture, invalidate, isSameChapter, isCurrent, publishCandidate };
}
