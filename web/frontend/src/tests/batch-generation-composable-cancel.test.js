import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration cancel action", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("cancels a batch", async () => {
    queueBatchComposablePostResponse(makeBatch({ status: "cancelled" }));

    const batch = createBatchGenerationComposable();
    await batch.cancelBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith(
      "/generator/batches/batch-1/cancel",
    );
    expect(batch.currentBatch.value.status).toBe("cancelled");
  });
});
