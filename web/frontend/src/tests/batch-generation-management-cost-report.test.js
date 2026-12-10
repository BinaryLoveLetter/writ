import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { batchCostReportPayload } from "./batch-generation-payloads";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration management cost report", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches batch cost report", async () => {
    queueBatchComposableGetResponse(batchCostReportPayload());

    const batch = createBatchGenerationComposable();
    const report = await batch.fetchCostReport("batch-1");

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/batches/batch-1/cost-report",
    );
    expect(report.variance.chapter_completion_rate).toBe(0.8);
  });
});
