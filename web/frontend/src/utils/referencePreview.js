export function previewResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function chaptersFromResponse(responseData) {
  return previewResponseData(responseData).chapters || [];
}

export function hasChapters(responseData) {
  return chaptersFromResponse(responseData).length > 0;
}

export function fullTextPath(referenceId, offset = 0, limit = 100000) {
  return `/references/${referenceId}/full-text?offset=${offset}&limit=${limit}`;
}

export function previewTextState(data = {}) {
  return {
    text: data.text || "暂无内容",
    offset: data.offset || 0,
    totalLength: data.total_length || 0,
    hasMore: data.has_more || false,
  };
}

export function previewAppendTextState(data = {}) {
  return {
    text: data.text || "",
    hasMore: data.has_more || false,
  };
}

export function chapterTextState(data = {}) {
  return {
    text: data.text || "暂无内容",
    chapterIndex: data.chapter_index,
    chapterTitle: data.chapter_title || "",
    hasNextChapter: data.next_index !== null && data.next_index !== undefined,
  };
}

export function nextPreviewOffset(currentOffset, text = "") {
  return currentOffset + text.length;
}
