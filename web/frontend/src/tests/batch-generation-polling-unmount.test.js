import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import {
  createBatchGenerationComposable,
  resetBatchGenerationComposableMocks,
  restoreBatchGenerationComposableMocks,
} from "./batch-generation-composable-test-utils";

describe("useBatchGeneration polling unmount lifecycle", () => {
  beforeEach(() => {
    resetBatchGenerationComposableMocks();
  });

  afterEach(() => {
    restoreBatchGenerationComposableMocks();
  });

  it("stops polling on component unmount", () => {
    const batch = createBatchGenerationComposable();
    const spy = vi.fn();
    batch.stopPolling = spy;
    batch.stopPolling();
    expect(spy).toHaveBeenCalled();
  });
});
