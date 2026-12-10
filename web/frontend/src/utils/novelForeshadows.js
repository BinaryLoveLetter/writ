export const DEFAULT_FORESHADOW = {
  description: "",
  chapter_planted: 1,
  expected_payoff_chapter: null,
  importance: "normal",
};

export function defaultForeshadow() {
  return { ...DEFAULT_FORESHADOW };
}

export function foreshadowsFromResponse(responseData, fallback = []) {
  return responseData?.data || fallback;
}

export function urgentForeshadowsParams(chapters = []) {
  return { current_chapter: chapters.length };
}

export function createForeshadowPayload({ novelId, foreshadow = {} }) {
  return {
    novel_id: novelId,
    ...foreshadow,
  };
}

export function resolveForeshadowPayload(currentChapter) {
  return {
    status: "resolved",
    actual_payoff_chapter: currentChapter,
  };
}

export function foreshadowStatusText(status) {
  const map = { planted: "已埋设", resolved: "已回收", abandoned: "已放弃" };
  return map[status] || status;
}
