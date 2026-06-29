import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { batchDiagnosticsPayload } from "./batch-generation-payloads";
import {
  axios,
  createBatchGenerationComposable,
  queueBatchComposableGetResponse,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration management reporting", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("fetches batch diagnostics", async () => {
    queueBatchComposableGetResponse(batchDiagnosticsPayload());

    const batch = createBatchGenerationComposable();
    const diagnostics = await batch.fetchDiagnostics("batch-1");

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/batches/batch-1/diagnostics",
    );
    expect(diagnostics.summary.failed_items).toBe(1);
    expect(batch.batchDiagnostics.value.items[0].failed_chapters).toEqual([3]);
  });
});
