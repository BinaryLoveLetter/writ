import { describe, expect, it } from "vitest";
import { applyNovelStatsToNovels } from "../utils/dashboardView";

describe("dashboardView apply stats utils", () => {
  it("applies novel stats to dashboard novels in place", () => {
    const novels = [
      { id: "novel-1", title: "第一部" },
      { id: "novel-2", title: "第二部", chapter_count: 2, total_words: 500 },
    ];

    applyNovelStatsToNovels(novels, [
      { id: "novel-1", chapter_count: 6, total_words: 3200 },
    ]);

    expect(novels).toEqual([
      { id: "novel-1", title: "第一部", chapter_count: 6, total_words: 3200 },
      { id: "novel-2", title: "第二部", chapter_count: 2, total_words: 500 },
    ]);
  });
});
