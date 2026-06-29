import { describe, expect, it } from "vitest";
import { buildCostEstimate } from "../utils/batchGenerationView";

describe("batchGenerationView cost estimate utils", () => {
  it("builds local batch cost estimates with warning and hard limit guards", () => {
    const estimate = buildCostEstimate([
      { total_chapters: 25, chapter_length: 3000 },
      { total_chapters: "bad", chapter_length: 1000 },
    ]);

    expect(estimate.item_count).toBe(2);
    expect(estimate.total_chapters).toBe(35);
    expect(estimate.estimated_total_calls).toBe(37);
    expect(estimate.requires_confirmation).toBe(true);
    expect(estimate.limit_exceeded).toBe(false);
    expect(estimate.warnings[0]).toContain("批次规模较大");

    const exceeded = buildCostEstimate(
      Array.from({ length: 6 }, () => ({
        total_chapters: 100,
        chapter_length: 8000,
      })),
    );
    expect(exceeded.limit_exceeded).toBe(true);
    expect(
      exceeded.warnings.some((warning) => warning.includes("作品数 6")),
    ).toBe(true);
  });
});
