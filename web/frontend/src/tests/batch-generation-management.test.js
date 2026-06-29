import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableDeleteResponse,
  queueBatchComposableGetResponse,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration management", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("deletes terminal batch from local list", async () => {
    queueBatchComposableDeleteResponse({ deleted: true, batch_id: "batch-1" });

    const batch = createBatchGenerationComposable();
    batch.batches.value = [makeBatch(), makeBatch({ batch_id: "batch-2" })];
    const deleted = await batch.deleteBatch("batch-1");

    expect(axios.delete).toHaveBeenCalledWith("/generator/batches/batch-1");
    expect(deleted).toBe(true);
    expect(batch.batches.value.map((b) => b.batch_id)).toEqual(["batch-2"]);
  });

  it("cleans up terminal batches and refreshes list", async () => {
    queueBatchComposablePostResponse({ deleted_count: 2, kept_latest: 5 });
    queueBatchComposableGetResponse([]);

    const batch = createBatchGenerationComposable();
    const result = await batch.cleanupBatches(5);

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/cleanup", {
      keep_latest_terminal: 5,
    });
    expect(result.deleted_count).toBe(2);
  });
});
