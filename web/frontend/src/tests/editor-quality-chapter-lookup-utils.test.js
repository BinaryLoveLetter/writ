import { describe, expect, it } from "vitest";
import { findChapterByNumber } from "../utils/editorQualityTools";

describe("editor quality chapter lookup utils", () => {
  it("finds updated chapters by chapter number", () => {
    const chapters = [
      { chapter_number: 1, content: "旧章" },
      { chapter_number: 2, content: "新章" },
    ];

    expect(findChapterByNumber(chapters, 2)).toEqual({
      chapter_number: 2,
      content: "新章",
    });
    expect(findChapterByNumber(chapters, 3)).toBeUndefined();
  });
});
