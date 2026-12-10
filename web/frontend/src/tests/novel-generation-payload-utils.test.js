import { describe, expect, it } from "vitest";
import {
  chapterCreatePayload,
  generatedChapterPayload,
} from "../utils/novelGenerationExport";

describe("novel generation payload utils", () => {
  it("builds generation and chapter-create payloads", () => {
    expect(
      generatedChapterPayload({
        novelId: "novel-1",
        chapterNumber: 4,
        genre: "悬疑",
        worldSetting: "近未来",
        characters: [{ name: "林舟", role: "主角", description: "调查员" }],
      }),
    ).toEqual({
      novel_id: "novel-1",
      chapter_title: "第4章",
      chapter_number: 4,
      outline: "",
      previous_chapter: "",
      genre: "悬疑",
      world_setting: "近未来",
      characters_info: "林舟(主角): 调查员",
    });

    expect(
      chapterCreatePayload({
        novelId: "novel-1",
        chapterNumber: 4,
        content: "章节正文",
      }),
    ).toEqual({
      novel_id: "novel-1",
      chapter_number: 4,
      title: "第4章",
      content: "章节正文",
      word_count: 4,
    });
  });
});
