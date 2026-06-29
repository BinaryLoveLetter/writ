import { describe, expect, it } from "vitest";
import { applyPresetConfig } from "../utils/generatorConfig";

describe("generatorConfig preset utils", () => {
  it("applies scale preset config fields in place", () => {
    const config = {
      total_chapters: 1,
      chapter_length: 1000,
      sequential_generation: false,
      context_window: 1,
      enable_volume_summary: false,
    };

    applyPresetConfig(config, "short_story", {
      total_chapters: 67,
      chapter_length: 3000,
    });

    expect(config).toEqual({
      total_chapters: 67,
      chapter_length: 3000,
      sequential_generation: true,
      context_window: 3,
      enable_volume_summary: true,
    });
  });
});
