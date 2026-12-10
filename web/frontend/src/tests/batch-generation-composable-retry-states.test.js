import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration retry computed states", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("does not expose start or cancel controls for completed_with_issues batches", async () => {
    queueBatchComposableGetResponse(
      makeBatch({
        status: "completed_with_issues",
        items: [
          {
            item_id: "item-1",
            batch_id: "batch-1",
            novel_id: "novel-1",
            task_id: "",
            status: "completed_with_issues",
            order_index: 0,
            config: { total_chapters: 10 },
            completed_chapters: [1, 2, 3],
            failed_chapters: [4],
            completed_chapter_count: 3,
            failed_chapter_count: 1,
            publish_readiness_score: 70,
            export_status: "warnings",
            error_summary: "第4章失败",
          },
        ],
        events: [],
      }),
    );

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(false);
    expect(batch.canCancel.value).toBe(false);
    expect(batch.canRetry.value).toBe(false);
  });
});
