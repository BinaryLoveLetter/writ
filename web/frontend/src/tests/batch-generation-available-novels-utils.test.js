import { describe, expect, it } from "vitest";
import { availableNovelsFromResponse } from "../utils/batchGenerationView";

describe("batchGenerationView available novels utils", () => {
  it("normalizes available novels from response envelopes", () => {
    const novels = [{ id: "novel-1", title: "夜航" }];

    expect(availableNovelsFromResponse({ data: novels })).toBe(novels);
    expect(availableNovelsFromResponse({})).toEqual([]);
  });
});
