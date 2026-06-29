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

describe("useBatchGeneration creation scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("creates a batch with novel items", async () => {
    queueBatchComposablePostResponse(
      makeBatch({ name: "新批次", total_items: 2 }),
    );
    queueBatchComposableGetResponse([makeBatch({ name: "新批次" })]);

    const batch = createBatchGenerationComposable();
    const result = await batch.createBatch("新批次", [
      { novel_id: "novel-1", total_chapters: 10, chapter_length: 3000 },
      { novel_id: "novel-2", total_chapters: 5, chapter_length: 3000 },
    ]);

    expect(axios.post).toHaveBeenCalledWith("/generator/batches", {
      name: "新批次",
      concurrency: 1,
      confirm_large_batch: false,
      items: [
        { novel_id: "novel-1", total_chapters: 10, chapter_length: 3000 },
        { novel_id: "novel-2", total_chapters: 5, chapter_length: 3000 },
      ],
    });
    expect(result.name).toBe("新批次");
    expect(batch.batchItems.value).toHaveLength(2);
  });
});
