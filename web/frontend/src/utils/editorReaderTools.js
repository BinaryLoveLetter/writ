export function readerSimulationResult(responseData, fallback = null) {
  return responseData?.data || fallback;
}

export function checklistResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function checklistGeneratePayload(novelId, chapterNumber = 1) {
  return {
    novel_id: novelId,
    chapter_number: chapterNumber,
  };
}

export function checklistCheckPayload(
  novelId,
  chapterNumber = 1,
  checklist = [],
) {
  return {
    novel_id: novelId,
    chapter_number: chapterNumber,
    checklist: checklist.length > 0 ? checklist : null,
  };
}
