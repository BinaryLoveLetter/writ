import { describe, expect, it } from "vitest";
import { selectedBatchItems } from "../utils/batchGenerationView";

describe("batchGenerationView create utils", () => {
  it("builds selected batch items from selected novels and configs", () => {
    expect(
      selectedBatchItems(["novel-1", "novel-2"], {
        "novel-1": { scale: "short_story", total_chapters: 12 },
        "novel-2": { scale: "novella", chapter_length: 2500 },
      }),
    ).toEqual([
      {
        novel_id: "novel-1",
        scale: "short_story",
        total_chapters: 12,
      },
      {
        novel_id: "novel-2",
        scale: "novella",
        chapter_length: 2500,
      },
    ]);
  });
});
