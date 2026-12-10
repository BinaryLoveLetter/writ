import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration retry availability states", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("exposes retry button disabled when no failed items", async () => {
    queueBatchComposableGetResponse(
      makeBatch({ status: "completed_with_issues" }),
    );

    const batch = createBatchGenerationComposable();
    await batch.fetchBatch("batch-1");

    expect(batch.canRetry.value).toBe(false);
  });
});
