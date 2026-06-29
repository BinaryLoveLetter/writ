import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration computed button states", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("exposes correct computed button states for pending batch", async () => {
    queueBatchComposableGetResponse(makeBatch({ status: "pending" }));

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(true);
    expect(batch.canPause.value).toBe(false);
    expect(batch.canCancel.value).toBe(true);
  });
});
