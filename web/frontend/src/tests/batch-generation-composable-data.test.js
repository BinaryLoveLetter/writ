import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { makeBatch } from "./batch-generation-mocks";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration data and creation scenarios", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches batches list", async () => {
    queueBatchComposableGetResponse([
      makeBatch({ name: "B1" }),
      makeBatch({ batch_id: "batch-2", name: "B2" }),
    ]);

    const batch = createBatchGenerationComposable();
    await batch.fetchBatches();

    expect(axios.get).toHaveBeenCalledWith("/generator/batches");
    expect(batch.batches.value).toHaveLength(2);
    expect(batch.batches.value[0].name).toBe("B1");
  });
});
