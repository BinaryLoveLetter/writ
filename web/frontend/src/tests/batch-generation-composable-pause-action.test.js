import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration pause action", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("pauses a running batch", async () => {
    queueBatchComposablePostResponse(makeBatch({ status: "paused" }));

    const batch = createBatchGenerationComposable();
    await batch.pauseBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/pause");
    expect(batch.currentBatch.value.status).toBe("paused");
  });
});
