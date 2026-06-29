import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch, makeBatchItem } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration running button states", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("exposes correct computed button states for running batch", async () => {
    queueBatchComposableGetResponse(
      makeBatch({
        status: "running",
        items: [
          makeBatchItem({
            item_id: "item-1",
            status: "running",
            config: { total_chapters: 10 },
          }),
          makeBatchItem({
            item_id: "item-2",
            novel_id: "novel-2",
            status: "pending",
            order_index: 1,
            config: { total_chapters: 5 },
          }),
        ],
        events: [],
      }),
    );

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(false);
    expect(batch.canPause.value).toBe(true);
    expect(batch.canCancel.value).toBe(true);
  });
});
