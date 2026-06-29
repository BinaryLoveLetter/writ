import { describe, expect, it } from "vitest";
import { chapterTextState } from "../utils/referencePreview";

describe("referencePreview chapter text state utils", () => {
  it("maps chapter text state and next chapter availability", () => {
    expect(
      chapterTextState({
        text: "章节正文",
        chapter_index: 2,
        chapter_title: "第三章",
        next_index: 3,
      }),
    ).toEqual({
      text: "章节正文",
      chapterIndex: 2,
      chapterTitle: "第三章",
      hasNextChapter: true,
    });

    expect(chapterTextState({ next_index: null })).toEqual({
      text: "暂无内容",
      chapterIndex: undefined,
      chapterTitle: "",
      hasNextChapter: false,
    });
  });
});
