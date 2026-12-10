export function novelGenerationResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function generatedChapterContentFromResponse(responseData) {
  return novelGenerationResponseData(responseData).content || "";
}

export function charactersInfo(characters = []) {
  return characters
    .map((character) => {
      return `${character.name}(${character.role}): ${character.description || ""}`;
    })
    .join("; ");
}

export function nextChapterNumber(chapters = []) {
  return (chapters.length || 0) + 1;
}

export function generatedChapterPayload({
  novelId,
  chapterNumber,
  genre,
  worldSetting,
  characters,
}) {
  return {
    novel_id: novelId,
    chapter_title: `第${chapterNumber}章`,
    chapter_number: chapterNumber,
    outline: "",
    previous_chapter: "",
    genre: genre || "",
    world_setting: worldSetting || "",
    characters_info: charactersInfo(characters),
  };
}

export function chapterCreatePayload({ novelId, chapterNumber, content }) {
  return {
    novel_id: novelId,
    chapter_number: chapterNumber,
    title: `第${chapterNumber}章`,
    content,
    word_count: content.length,
  };
}

export function exportResponseData(responseData, fallback = "") {
  return responseData?.data || responseData || fallback;
}

export function exportContent(data) {
  return data?.content || data || "";
}

export function exportFileMeta(title, format = "txt") {
  if (format === "markdown") {
    return {
      filename: `${title}.md`,
      mimeType: "text/markdown",
    };
  }

  return {
    filename: `${title}.txt`,
    mimeType: "text/plain",
  };
}
