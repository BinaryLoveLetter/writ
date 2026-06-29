export function narrativeResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function foreshadowItemsFromResponse(responseData) {
  const data = narrativeResponseData(responseData, []);
  if (Array.isArray(data)) return data;
  return data.hooks || data.foreshadows || [];
}

export function branchStatusFromResponse(responseData) {
  return responseData?.data || null;
}

export function branchChoicesFromResponse(responseData) {
  return narrativeResponseData(responseData, {})?.choices || [];
}

export function choicePayload(choiceId) {
  return { choice_id: choiceId };
}

export function tkgStatsFromResponse(responseData) {
  return responseData?.data || null;
}

export function tkgConflictsFromResponse(responseData) {
  return narrativeResponseData(responseData, {})?.conflicts || [];
}

export function tkgExtractPayload(novelId, chapterNumber) {
  return {
    novel_id: novelId,
    chapter_number: chapterNumber,
  };
}

export function tkgAddedFromResponse(responseData) {
  return narrativeResponseData(responseData, {})?.added || 0;
}
