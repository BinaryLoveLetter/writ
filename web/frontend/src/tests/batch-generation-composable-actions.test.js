import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposablePostResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration action and state scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("starts a batch and begins polling", async () => {
    queueBatchComposablePostResponse(makeBatch({ status: "running" }));

    const batch = createBatchGenerationComposable();
    await batch.startBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/start");
    expect(batch.currentBatch.value.status).toBe("running");
  });
});
