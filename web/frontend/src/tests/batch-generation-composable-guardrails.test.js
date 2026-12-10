import { describe, it, expect, beforeEach, afterEach } from "vitest";
import {
  createBatchGenerationComposable,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration local cost guardrails", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("computes local guardrails for oversized batch creation", () => {
    const batch = createBatchGenerationComposable();
    const estimate = batch.buildCostEstimate([
      { novel_id: "novel-1", total_chapters: 500, chapter_length: 8000 },
      { novel_id: "novel-2", total_chapters: 500, chapter_length: 8000 },
    ]);

    expect(estimate.limit_exceeded).toBe(true);
    expect(estimate.total_chapters).toBe(1000);
    expect(estimate.estimated_total_calls).toBe(1002);
  });
});
