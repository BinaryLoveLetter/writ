import { describe, expect, it } from "vitest";
import {
  estimatedGenerationCost,
  estimatedGenerationTime,
  estimatedWordsForConfig,
} from "../utils/generatorConfig";

describe("generator config estimate utils", () => {
  it("derives estimates from generator config", () => {
    const config = {
      total_chapters: 20,
      chapter_length: 3000,
      sequential_generation: true,
      chapter_timeout_seconds: 600,
    };

    expect(estimatedWordsForConfig(config)).toBe("6");
    expect(estimatedGenerationTime(config)).toBe("1小时");
    expect(estimatedGenerationCost(config)).toBe("0.45");
  });
});
