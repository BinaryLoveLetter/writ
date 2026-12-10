import { describe, expect, it } from "vitest";
import { selfCheckPayload } from "../utils/editorAiActions";

describe("editorAiActions self-check utils", () => {
  it("builds self-check payloads", () => {
    expect(
      selfCheckPayload({
        content: "章节正文",
        chapterNumber: 3,
        genre: "玄幻",
        novelId: "novel-1",
        chapterId: "chapter-1",
      }),
    ).toEqual({
      content: "章节正文",
      chapter_num: 3,
      genre: "玄幻",
      novel_id: "novel-1",
      chapter_id: "chapter-1",
      auto_save: true,
    });
  });
});
