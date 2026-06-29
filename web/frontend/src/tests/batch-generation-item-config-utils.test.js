import { describe, expect, it } from "vitest";
import {
  batchItemConfigWithPreset,
  batchItemConfigWithValue,
  defaultBatchItemConfig,
  ensureBatchItemConfig,
} from "../utils/batchGenerationView";

describe("batchGenerationView item config utils", () => {
  it("builds immutable batch item configs for create forms", () => {
    expect(defaultBatchItemConfig()).toEqual({
      scale: "short_story",
      total_chapters: 67,
      chapter_length: 3000,
      checkpoint_interval: 1,
      chapter_timeout_seconds: 600,
    });

    const initialConfigs = {};
    const withDefault = ensureBatchItemConfig(initialConfigs, "novel-1");
    expect(initialConfigs).toEqual({});
    expect(withDefault["novel-1"]).toEqual(defaultBatchItemConfig());
    expect(ensureBatchItemConfig(withDefault, "novel-1")).toBe(withDefault);

    const withPreset = batchItemConfigWithPreset(
      withDefault,
      "novel-1",
      "novella",
      { total_chapters: 24, chapter_length: 2500 },
    );
    expect(withPreset).toEqual({
      "novel-1": {
        ...defaultBatchItemConfig(),
        scale: "novella",
        total_chapters: 24,
        chapter_length: 2500,
      },
    });
    expect(withPreset).not.toBe(withDefault);

    expect(batchItemConfigWithPreset(withDefault, "novel-1", "x", null)).toBe(
      withDefault,
    );

    const withValue = batchItemConfigWithValue(
      withPreset,
      "novel-2",
      "chapter_timeout_seconds",
      900,
    );
    expect(withValue["novel-2"]).toEqual({
      chapter_timeout_seconds: 900,
    });
    expect(withPreset["novel-2"]).toBeUndefined();
  });
});
