import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { batchExportSummaryPayload } from "./batch-generation-payloads";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration management export summary reporting", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches batch export summary", async () => {
    queueBatchComposableGetResponse(batchExportSummaryPayload());

    const batch = createBatchGenerationComposable();
    const summary = await batch.fetchExportSummary("batch-1");

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/batches/batch-1/export-summary",
      {
        params: { format: "txt" },
      },
    );
    expect(summary.exportable_count).toBe(1);
    expect(batch.batchExportSummary.value.content_included).toBe(false);
  });
});
