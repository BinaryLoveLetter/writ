import { ref } from "vue";
import axios from "../utils/axios";
import {
  chapterTextState,
  chaptersFromResponse,
  fullTextPath,
  hasChapters,
  nextPreviewOffset,
  previewAppendTextState,
  previewResponseData,
  previewTextState,
} from "../utils/referencePreview";

export function useReferencePreview() {
  const previewRef = ref(null);
  const previewText = ref("");
  const previewLoading = ref(false);
  const previewLoadingMore = ref(false);
  const previewOffset = ref(0);
  const previewTotalLength = ref(0);
  const previewHasMore = ref(false);
  const previewModalRef = ref(null);
  const showChapterList = ref(false);
  const chapterList = ref([]);
  const chapterLoading = ref(false);
  const currentChapterIndex = ref(-1);
  const currentChapterTitle = ref("");
  const hasNextChapter = ref(false);

  function resetPreview(refItem) {
    previewRef.value = refItem;
    previewText.value = "";
    previewOffset.value = 0;
    previewTotalLength.value = 0;
    previewHasMore.value = false;
    previewLoading.value = true;
    currentChapterIndex.value = -1;
    currentChapterTitle.value = "";
    chapterList.value = [];
    showChapterList.value = false;
    hasNextChapter.value = false;
  }

  async function previewReference(refItem) {
    incrementView(refItem);
    resetPreview(refItem);

    try {
      const chapterResponse = await axios.get(
        `/references/${refItem.id}/chapters`,
      );
      if (hasChapters(chapterResponse.data)) {
        chapterList.value = chaptersFromResponse(chapterResponse.data);
        showChapterList.value = true;
        await loadChapterText(0);
        return;
      }

      const response = await axios.get(fullTextPath(refItem.id));
      const textState = previewTextState(previewResponseData(response.data));
      previewText.value = textState.text;
      previewOffset.value = textState.offset;
      previewTotalLength.value = textState.totalLength;
      previewHasMore.value = textState.hasMore;
      currentChapterIndex.value = -1;
      hasNextChapter.value = false;
    } catch (error) {
      console.error("加载全文失败:", error);
      previewText.value = refItem.summary || "暂无内容";
    } finally {
      previewLoading.value = false;
    }
  }

  async function loadChapterText(chapterIndex) {
    if (!previewRef.value) return;
    previewLoading.value = true;
    previewText.value = "";

    try {
      const response = await axios.get(
        `/references/${previewRef.value.id}/chapters/${chapterIndex}`,
      );
      const textState = chapterTextState(previewResponseData(response.data));
      previewText.value = textState.text;
      currentChapterIndex.value = textState.chapterIndex;
      currentChapterTitle.value = textState.chapterTitle;
      hasNextChapter.value = textState.hasNextChapter;
      previewTotalLength.value = 0;
      previewHasMore.value = false;

      previewModalRef.value?.scrollContentToTop?.();
    } catch (error) {
      console.error("加载章节失败:", error);
      previewText.value = "加载失败";
    } finally {
      previewLoading.value = false;
    }
  }

  function jumpToChapter(index) {
    loadChapterText(index);
  }

  function prevChapter() {
    if (currentChapterIndex.value > 0) {
      loadChapterText(currentChapterIndex.value - 1);
    }
  }

  function nextChapter() {
    if (hasNextChapter.value) {
      loadChapterText(currentChapterIndex.value + 1);
    }
  }

  async function loadMoreText() {
    if (!previewRef.value || previewLoadingMore.value || !previewHasMore.value)
      return;
    previewLoadingMore.value = true;

    try {
      const nextOffset = nextPreviewOffset(
        previewOffset.value,
        previewText.value,
      );
      const response = await axios.get(
        fullTextPath(previewRef.value.id, nextOffset),
      );
      const textState = previewAppendTextState(
        previewResponseData(response.data),
      );
      previewText.value += textState.text;
      previewOffset.value = nextOffset;
      previewHasMore.value = textState.hasMore;
    } catch (error) {
      console.error("加载更多失败:", error);
    } finally {
      previewLoadingMore.value = false;
    }
  }

  function onReaderScroll(el) {
    if (!el || previewLoadingMore.value || !previewHasMore.value) return;
    if (el.scrollHeight - el.scrollTop - el.clientHeight < 200) {
      loadMoreText();
    }
  }

  async function incrementView(refItem) {
    try {
      await axios.put(`/references/increment-view/${refItem.id}`);
      if (refItem.view_count !== undefined) refItem.view_count++;
    } catch (error) {
      console.warn("浏览计数更新失败:", error);
    }
  }

  return {
    previewRef,
    previewText,
    previewLoading,
    previewLoadingMore,
    previewOffset,
    previewTotalLength,
    previewHasMore,
    previewModalRef,
    showChapterList,
    chapterList,
    chapterLoading,
    currentChapterIndex,
    currentChapterTitle,
    hasNextChapter,
    previewReference,
    jumpToChapter,
    prevChapter,
    nextChapter,
    onReaderScroll,
  };
}
