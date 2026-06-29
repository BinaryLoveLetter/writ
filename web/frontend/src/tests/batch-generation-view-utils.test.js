import { describe, expect, it } from "vitest";
import { nextSelectedNovelState } from "../utils/batchGenerationView";

describe("batchGenerationView utils", () => {
  it("toggles selected novel state", () => {
    const added = nextSelectedNovelState({
      selectedNovelIds: [],
      itemConfigs: {},
      novelId: "novel-1",
    });
    expect(added.selectedNovelIds).toEqual(["novel-1"]);
    expect(added.itemConfigs["novel-1"]).toMatchObject({
      scale: "short_story",
      total_chapters: 67,
    });

    expect(
      nextSelectedNovelState({
        selectedNovelIds: ["novel-1", "novel-2"],
        itemConfigs: added.itemConfigs,
        novelId: "novel-1",
      }),
    ).toEqual({
      selectedNovelIds: ["novel-2"],
      itemConfigs: added.itemConfigs,
    });
  });
});
