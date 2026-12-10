import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration retry action scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("retries failed items in a batch", async () => {
    queueBatchComposablePostResponse(
      makeBatch({
        status: "running",
        items: [
          {
            item_id: "item-1",
            batch_id: "batch-1",
            novel_id: "novel-1",
            task_id: "",
            status: "pending",
            order_index: 0,
            config: { total_chapters: 10 },
            completed_chapters: [],
            failed_chapters: [],
            completed_chapter_count: 0,
            failed_chapter_count: 0,
            publish_readiness_score: null,
            export_status: "",
            error_summary: "",
          },
          {
            item_id: "item-2",
            batch_id: "batch-1",
            novel_id: "novel-2",
            task_id: "",
            status: "pending",
            order_index: 1,
            config: { total_chapters: 5 },
            completed_chapters: [],
            failed_chapters: [],
            completed_chapter_count: 0,
            failed_chapter_count: 0,
            publish_readiness_score: null,
            export_status: "",
            error_summary: "",
          },
        ],
        events: [],
      }),
    );

    const batch = createBatchGenerationComposable();
    await batch.retryFailed("batch-1");

    expect(axios.post).toHaveBeenCalledWith(
      "/generator/batches/batch-1/retry-failed",
    );
  });
});
