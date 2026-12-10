export function nextChapterNumber(chapters = []) {
  if (!chapters.length) return 1;
  return Math.max(...chapters.map((chapter) => chapter.chapter_number)) + 1;
}

export function newChapterPayload({ novelId, chapters = [] }) {
  const chapterNumber = nextChapterNumber(chapters);
  return {
    novel_id: novelId,
    chapter_number: chapterNumber,
    title: `第${chapterNumber}章`,
    content: "",
  };
}

export function outlinesFromResponse(responseData, fallback = []) {
  const outlines = responseData?.data ?? responseData ?? fallback;
  return Array.isArray(outlines) ? outlines : fallback;
}

export function outlineTextForChapterFromResponse(responseData, chapterNumber) {
  if (responseData?.success === false) return "";
  const found = outlinesFromResponse(responseData).find(
    (outline) => outline.chapter_number === chapterNumber,
  );
  return found?.outline || "";
}

export function nextOutlineNumber({ outlines = [], chapters = [] }) {
  if (!outlines.length) return chapters.length + 1;
  return (
    Math.max(...outlines.map((outline) => outline.chapter_number || 0)) + 1
  );
}

export function newOutlineRow({ outlines = [], chapters = [] }) {
  return {
    chapter_number: nextOutlineNumber({ outlines, chapters }),
    title: "",
    outline: "",
    isNew: true,
  };
}

export function outlineSavePayload(outline = {}) {
  return {
    title: outline.title || "",
    outline: outline.outline || "",
  };
}
