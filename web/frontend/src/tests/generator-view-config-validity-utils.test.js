import { describe, expect, it } from "vitest";
import { isGeneratorConfigValid } from "../utils/generatorView";

describe("generatorView config validity re-export", () => {
  it("re-exports generator config validity helpers", () => {
    expect(
      isGeneratorConfigValid({
        total_chapters: 20,
        chapter_length: 3000,
        chapter_timeout_seconds: 600,
      }),
    ).toBe(true);
  });
});
