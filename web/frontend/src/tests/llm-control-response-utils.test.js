import { describe, expect, it } from "vitest";
import { llmControlReportFromResponse } from "../utils/llmControlView";

describe("llmControlView response utils", () => {
  it("normalizes nested and flat LLM control report responses", () => {
    const nestedReport = { usage: { total_calls: 3 } };
    const flatReport = { usage: { total_calls: 2 } };
    const fallbackReport = { usage: { total_calls: 0 } };

    expect(llmControlReportFromResponse({ data: nestedReport })).toBe(
      nestedReport,
    );
    expect(llmControlReportFromResponse(flatReport)).toBe(flatReport);
    expect(llmControlReportFromResponse(null, fallbackReport)).toBe(
      fallbackReport,
    );
  });
});
