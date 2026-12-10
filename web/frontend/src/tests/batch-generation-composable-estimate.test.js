import { describe, it, expect, beforeEach, afterEach } from "vitest";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration estimate scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("updates batch creation estimate from estimate endpoint", async () => {
    queueBatchComposablePostResponse({
      cost_estimate: {
        item_count: 1,
        total_chapters: 67,
        estimated_words: 201000,
        estimated_tokens: 361800,
        estimated_writing_calls: 67,
        estimated_monitoring_calls: 1,
        estimated_total_calls: 68,
        requires_confirmation: true,
        limit_exceeded: false,
        warnings: ["批次规模较大"],
      },
    });

    const batch = createBatchGenerationComposable();
    const estimate = await batch.estimateBatch([
      { novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 },
    ]);

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/estimate", {
      name: "",
      concurrency: 1,
      items: [
        { novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 },
      ],
    });
    expect(estimate.requires_confirmation).toBe(true);
    expect(batch.needsLargeBatchConfirmation.value).toBe(true);
  });
});
