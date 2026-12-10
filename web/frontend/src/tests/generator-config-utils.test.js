import { describe, expect, it } from "vitest";
import {
  DEFAULT_GENERATOR_CONFIG,
  PRESET_CONFIGS,
  SCALE_PRESETS,
  VOLUME_PRESET_MAP,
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

  it("exposes the observation record 210-case preset", () => {
    expect(SCALE_PRESETS).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          value: "observation_210",
          label: "观察录210篇",
          detail: "210篇·7卷",
        }),
      ]),
    );
    expect(PRESET_CONFIGS.observation_210).toEqual(
      expect.objectContaining({
        total_chapters: 210,
        chapter_length: 3000,
        volumes: 7,
        chapters_per_volume: 30,
      }),
    );
    expect(VOLUME_PRESET_MAP.observation_210).toBe("持刃观生观察录(210篇)");
  });
});
