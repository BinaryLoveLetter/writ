import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration composable", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("stops polling when batch reaches terminal status", async () => {
    queueBatchComposableGetResponse(makeBatch({ status: "running" }));
    queueBatchComposableGetResponse(makeBatch({ status: "completed" }));
    queueBatchComposableGetResponse({ summary: {}, items: [] });
    queueBatchComposableGetResponse([]);
    queueBatchComposableGetResponse({
      publishable: 1,
      with_warnings: 0,
      with_blockers: 0,
      failed: 0,
      average_score: 95,
      next_actions: [],
    });
    queueBatchComposableGetResponse({ summary: {}, items: [] });

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");
    batch.startPolling("batch-1");

    expect(batch.currentBatch.value.status).toBe("running");

    await vi.advanceTimersByTimeAsync(4000);

    expect(batch.currentBatch.value.status).toBe("completed");
  });
});
