import { describe, expect, it } from "vitest";
import { generatorStartPayload } from "../utils/generatorActions";

describe("generatorActions utils", () => {
  it("builds generator start payloads with scale and volume guards", () => {
    const config = {
      total_chapters: 12,
      start_chapter: 3,
      chapter_length: 3000,
      creativity: 0.7,
      max_concurrent: 2,
      enable_quality_check: true,
      strict_publish_gate: true,
      long_serial_mode: true,
      auto_retry: true,
      max_retries: 3,
      api_rate_limit: 60,
      sequential_generation: false,
      context_window: 8,
      enable_volume_summary: true,
      chapter_timeout_seconds: 600,
      checkpoint_interval: 2,
    };
    const volumes = [{ volume_number: 1, start_chapter: 1, end_chapter: 12 }];

    expect(
      generatorStartPayload({
        novelId: "novel-1",
        config,
        selectedScale: "novel",
        volumes,
      }),
    ).toEqual({
      novel_id: "novel-1",
      start_chapter: 3,
      total_chapters: 12,
      chapter_length: 3000,
      creativity: 0.7,
      max_concurrent: 2,
      enable_quality_check: true,
      strict_publish_gate: true,
      long_serial_mode: true,
      auto_retry: true,
      max_retries: 3,
      api_rate_limit: 60,
      sequential_generation: false,
      context_window: 8,
      enable_volume_summary: true,
      chapter_timeout_seconds: 600,
      checkpoint_interval: 2,
      scale: "novel",
      volumes,
    });

    expect(
      generatorStartPayload({
        novelId: "novel-1",
        config,
        selectedScale: "custom",
        volumes: [],
      }),
    ).not.toHaveProperty("scale");
  });
});
