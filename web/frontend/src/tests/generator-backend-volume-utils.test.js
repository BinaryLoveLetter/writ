import { describe, expect, it } from "vitest";
import { normalizeBackendVolumes } from "../utils/generatorActions";

describe("generator backend volume utils", () => {
  it("normalizes backend volume ranges with title and outline fallbacks", () => {
    expect(
      normalizeBackendVolumes([
        { volume_number: 1, start_chapter: 1, end_chapter: 10 },
        {
          volume_number: 2,
          title: "终局",
          outline: "收束主线",
          start_chapter: 11,
          end_chapter: 20,
        },
      ]),
    ).toEqual([
      {
        volume_number: 1,
        title: "第1卷",
        outline: "",
        start_chapter: 1,
        end_chapter: 10,
        core_positioning: "",
        story_types: "",
        volume_theme: "",
      },
      {
        volume_number: 2,
        title: "终局",
        outline: "收束主线",
        start_chapter: 11,
        end_chapter: 20,
        core_positioning: "",
        story_types: "",
        volume_theme: "",
      },
    ]);
  });
});
