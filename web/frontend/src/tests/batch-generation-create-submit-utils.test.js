import { describe, expect, it } from "vitest";
import { canSubmitBatchCreate } from "../utils/batchGenerationView";

describe("batchGenerationView create submit utils", () => {
  it("guards create submission by selection, loading and confirmation state", () => {
    expect(
      canSubmitBatchCreate({
        selectedNovelCount: 0,
        loading: false,
        createGuardrailExceeded: false,
        needsLargeBatchConfirmation: false,
        confirmLargeBatch: false,
      }),
    ).toBe(false);

    expect(
      canSubmitBatchCreate({
        selectedNovelCount: 2,
        loading: false,
        createGuardrailExceeded: false,
        needsLargeBatchConfirmation: true,
        confirmLargeBatch: false,
      }),
    ).toBe(false);

    expect(
      canSubmitBatchCreate({
        selectedNovelCount: 2,
        loading: false,
        createGuardrailExceeded: false,
        needsLargeBatchConfirmation: true,
        confirmLargeBatch: true,
      }),
    ).toBe(true);
  });
});
