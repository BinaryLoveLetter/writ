import { describe, expect, it } from "vitest";
import {
  newChapterPayload,
  nextChapterNumber,
} from "../utils/novelChapterOutlines";

describe("novelChapterOutlines utils", () => {
  it("builds new chapter payloads from existing chapter numbers", () => {
    expect(nextChapterNumber([])).toBe(1);
    expect(
      newChapterPayload({
        novelId: 7,
        chapters: [{ chapter_number: 1 }, { chapter_number: 3 }],
      }),
    ).toEqual({
      novel_id: 7,
      chapter_number: 4,
      title: "第4章",
      content: "",
    });
  });
});
