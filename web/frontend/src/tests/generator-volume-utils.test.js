import { describe, expect, it } from "vitest";
import { buildVolumeListItems } from "../utils/generatorActions";

describe("generator volume utils", () => {
  it("builds frontend volume ranges with chapter fallbacks", () => {
    expect(buildVolumeListItems(3, 2, 5)).toEqual([
      {
        volume_number: 1,
        title: "第1卷",
        outline: "",
        start_chapter: 1,
        end_chapter: 2,
        core_positioning: "",
        story_types: "",
        volume_theme: "",
      },
      {
        volume_number: 2,
        title: "第2卷",
        outline: "",
        start_chapter: 3,
        end_chapter: 4,
        core_positioning: "",
        story_types: "",
        volume_theme: "",
      },
      {
        volume_number: 3,
        title: "第3卷",
        outline: "",
        start_chapter: 5,
        end_chapter: 5,
        core_positioning: "",
        story_types: "",
        volume_theme: "",
      },
    ]);
  });
});
