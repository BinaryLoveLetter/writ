import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch, makeBatchItem } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration retry enabled state", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("exposes retry button enabled when failed items exist", async () => {
    queueBatchComposableGetResponse(
      makeBatch({
        status: "completed_with_issues",
        items: [
          makeBatchItem({
            item_id: "item-1",
            status: "completed",
            config: { total_chapters: 10 },
            completed_chapters: [1, 2, 3],
            completed_chapter_count: 3,
          }),
          makeBatchItem({
            item_id: "item-2",
            novel_id: "novel-2",
            status: "failed",
            order_index: 1,
            config: { total_chapters: 5 },
            failed_chapters: [1],
            failed_chapter_count: 1,
            error_summary: "章节1超时",
          }),
        ],
        events: [],
      }),
    );

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(batch.canRetry.value).toBe(true);
  });
});
