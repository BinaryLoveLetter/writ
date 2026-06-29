import { describe, expect, it } from "vitest";
import { actionableBatchDiagnostics } from "../utils/batchGenerationView";

describe("batchGenerationView diagnostics utils", () => {
  it("filters actionable diagnostics", () => {
    expect(
      actionableBatchDiagnostics({
        items: [
          { id: "ok", error_category: "ok" },
          { id: "missing" },
          { id: "failed", error_category: "task_failed" },
        ],
      }),
    ).toEqual([{ id: "failed", error_category: "task_failed" }]);
  });
});
