import { describe, expect, it } from "vitest";
import { isGeneratorConfigValid } from "../utils/generatorConfig";

describe("generator config validity utils", () => {
  it("validates generator config numeric boundaries", () => {
    const config = {
      total_chapters: 20,
      chapter_length: 3000,
      chapter_timeout_seconds: 600,
    };

    expect(isGeneratorConfigValid(config)).toBe(true);
    expect(
      isGeneratorConfigValid({
        ...config,
        chapter_timeout_seconds: 30,
      }),
    ).toBe(false);
    expect(isGeneratorConfigValid({ ...config, total_chapters: 1001 })).toBe(
      false,
    );
    expect(
      isGeneratorConfigValid({
        ...config,
        total_chapters: 3334,
        long_serial_mode: true,
      }),
    ).toBe(true);
  });
});
