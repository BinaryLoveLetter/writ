import { describe, expect, it } from "vitest";
import { normalizeNovelStats } from "../utils/dashboardView";

describe("dashboardView utils", () => {
  it("normalizes novel stats", () => {
    expect(
      normalizeNovelStats([
        {
          id: "novel-1",
          title: "第一部",
          genre: "玄幻",
          chapter_count: 3,
          total_words: 1200,
        },
        { id: "novel-2", title: "第二部" },
      ]),
    ).toEqual({
      totalWords: 1200,
      details: [
        {
          id: "novel-1",
          title: "第一部",
          genre: "玄幻",
          chapter_count: 3,
          total_words: 1200,
        },
        {
          id: "novel-2",
          title: "第二部",
          genre: undefined,
          chapter_count: 0,
          total_words: 0,
        },
      ],
    });
  });
});
