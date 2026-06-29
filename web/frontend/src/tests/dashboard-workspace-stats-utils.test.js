import { describe, expect, it } from "vitest";
import { workspaceNovelsWithStats } from "../utils/dashboardView";

describe("dashboardView workspace stats utils", () => {
  it("merges recent novels with word details for workspace cards", () => {
    expect(
      workspaceNovelsWithStats(
        [
          { id: "novel-1", title: "第一部", chapter_count: 1 },
          { id: "novel-2", title: "第二部", total_words: 500 },
        ],
        [{ id: "novel-1", chapter_count: 6, total_words: 3200 }],
      ),
    ).toEqual([
      {
        id: "novel-1",
        title: "第一部",
        chapter_count: 6,
        total_words: 3200,
      },
      {
        id: "novel-2",
        title: "第二部",
        chapter_count: 0,
        total_words: 500,
      },
    ]);
  });
});
