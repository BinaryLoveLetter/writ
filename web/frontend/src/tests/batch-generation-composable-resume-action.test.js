import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration resume action", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("resumes a paused batch", async () => {
    queueBatchComposablePostResponse(makeBatch({ status: "running" }));

    const batch = createBatchGenerationComposable();
    await batch.resumeBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith(
      "/generator/batches/batch-1/resume",
    );
    expect(batch.currentBatch.value.status).toBe("running");
  });
});
