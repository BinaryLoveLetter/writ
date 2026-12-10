import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration filtered data scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches filtered batches list", async () => {
    queueBatchComposableGetResponse([
      makeBatch({ name: "Done", status: "completed" }),
    ]);

    const batch = createBatchGenerationComposable();
    await batch.fetchBatches({ status: "completed", limit: 25 });

    expect(axios.get).toHaveBeenCalledWith("/generator/batches", {
      params: { status: "completed", limit: 25 },
    });
    expect(batch.batches.value[0].status).toBe("completed");
  });
});
