export function aiActionResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function generatedChapterContent(responseData) {
  return aiActionResponseData(responseData).content || "";
}

export function continuationSuggestion(responseData) {
  return aiActionResponseData(responseData).suggestion || "";
}

export function consistencyIssues(responseData) {
  return aiActionResponseData(responseData).issues || "";
}

export function consistencyQuality(responseData) {
  return aiActionResponseData(responseData).quality || null;
}

export function directorExpandPayload({
  input,
  inputType,
  novelId,
  chapterNumber,
}) {
  const payload = {
    user_input: input.trim(),
    input_type: inputType || null,
  };

  if (novelId) {
    payload.novel_id = novelId;
    payload.chapter_number = chapterNumber || 0;
  }

  return payload;
}

export function directorResultFromResponse(responseData) {
  return aiActionResponseData(responseData);
}

export function summaryText(responseData) {
  return aiActionResponseData(responseData).summary || "";
}

export function expandSelectionPayload(novelId, selectedText, expandType) {
  return {
    novel_id: novelId,
    selected_text: selectedText,
    expand_type: expandType,
  };
}

export function expansionDataFromResponse(responseData) {
  return aiActionResponseData(responseData);
}

export function selfCheckPayload({
  content,
  chapterNumber,
  genre,
  novelId,
  chapterId,
}) {
  return {
    content,
    chapter_num: chapterNumber || 1,
    genre: genre || "",
    novel_id: novelId,
    chapter_id: chapterId,
    auto_save: true,
  };
}

export function selfCheckResultText(data = {}) {
  const checkResult = data.check_result || "";
  const overall = data.verdict || "";
  const rating = data.overall_rating || "";

  let resultText = `🩺 章节自检结果\n`;
  if (overall) {
    resultText += `综合判定：${verdictText(overall)}\n`;
  }
  if (rating) resultText += `评分：${rating}\n\n`;
  resultText += checkResult;

  return resultText;
}

export function verdictText(verdict) {
  if (verdict === "PASS") return "✅ 通过";
  if (verdict === "PARTIAL") return "⚠️ 部分通过";
  return "❌ 未通过";
}
