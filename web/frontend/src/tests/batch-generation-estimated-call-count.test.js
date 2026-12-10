import { describe, expect, it } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import { createBatchGenerationComposable } from "./batch-generation-composable-test-utils";

describe("useBatchGeneration estimated call count", () => {
  it("estimates total chapter count for batch overview", () => {
    const batch = createBatchGenerationComposable();
    const items = [
      { status: "pending", config: { total_chapters: 10 } },
      { status: "pending", config: { total_chapters: 5 } },
    ];
    batch.batchItems.value = items;
    batch.currentBatch.value = makeBatch({ total_items: 2 });

    expect(batch.estimatedCallCount.value).toBe(15);
  });
});
