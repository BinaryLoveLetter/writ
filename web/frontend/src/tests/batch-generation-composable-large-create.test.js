import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration large batch creation", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("creates a confirmed large batch when requested", async () => {
    queueBatchComposablePostResponse(
      makeBatch({ name: "大批次", total_items: 1 }),
    );
    queueBatchComposableGetResponse([makeBatch({ name: "大批次" })]);

    const batch = createBatchGenerationComposable();
    await batch.createBatch(
      "大批次",
      [{ novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 }],
      { confirmLargeBatch: true },
    );

    expect(axios.post).toHaveBeenCalledWith("/generator/batches", {
      name: "大批次",
      concurrency: 1,
      confirm_large_batch: true,
      items: [
        { novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 },
      ],
    });
  });
});
