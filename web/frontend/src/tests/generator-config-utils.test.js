import { describe, expect, it } from "vitest";
import {
  DEFAULT_GENERATOR_CONFIG,
  PRESET_CONFIGS,
} from "../utils/generatorConfig";

describe("generatorConfig utils", () => {
  it("keeps default generator config aligned with the short story preset", () => {
    expect(DEFAULT_GENERATOR_CONFIG).toEqual(
      expect.objectContaining({
        total_chapters: 67,
        chapter_length: 3000,
        creativity: 0.7,
        max_concurrent: 3,
        strict_publish_gate: false,
        long_serial_mode: false,
        chapter_timeout_seconds: 600,
      }),
    );
    expect(PRESET_CONFIGS.short_story).toEqual(
      expect.objectContaining({
        total_chapters: 67,
        chapter_length: 3000,
      }),
    );
  });
});
