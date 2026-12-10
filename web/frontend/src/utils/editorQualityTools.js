export function qualityNestedResult(responseData, fallback = null) {
  return responseData?.data || fallback;
}

export function qualityResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function settledQualityResponseData(result, fallback = null) {
  if (result?.status !== "fulfilled" || !result.value) return fallback;
  return qualityResponseData(result.value.data, fallback);
}

export function qualityResponseList(responseData, fallback = []) {
  return responseData?.data || responseData || fallback;
}

export function aiProbabilityPercent(detectData = {}) {
  return ((detectData.ai_probability || 0) * 100).toFixed(1);
}

export function findChapterByNumber(chapters = [], chapterNumber) {
  return chapters.find((chapter) => chapter.chapter_number === chapterNumber);
}
