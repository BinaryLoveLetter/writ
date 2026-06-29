import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration batch detail data", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches single batch detail with items and events", async () => {
    queueBatchComposableGetResponse(
      makeBatch({
        status: "running",
        completed_items: 1,
        items: [
          {
            item_id: "item-1",
            batch_id: "batch-1",
            novel_id: "novel-1",
            task_id: "task-123",
            status: "completed",
            order_index: 0,
            config: { total_chapters: 10 },
            completed_chapters: [1, 2, 3],
            failed_chapters: [],
            completed_chapter_count: 3,
            failed_chapter_count: 0,
            publish_readiness_score: 95.5,
            export_status: "exported",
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
        events: [
          {
            id: "ev-1",
            event_type: "batch_started",
            message: "批次开始",
            severity: "info",
            created_at: "",
          },
        ],
      }),
    );

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(axios.get).toHaveBeenCalledWith("/generator/batches/batch-1");
    expect(batch.currentBatch.value.status).toBe("running");
    expect(batch.batchItems.value).toHaveLength(2);
    expect(batch.batchEvents.value).toHaveLength(1);
    expect(batch.batchItems.value[0].status).toBe("completed");
  });
});
