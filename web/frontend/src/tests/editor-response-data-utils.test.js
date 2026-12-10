import { describe, expect, it } from "vitest";
import { costReportFromResponse } from "../utils/editorResponseData";

describe("editorResponseData utils", () => {
  it("normalizes cost report responses with a null fallback", () => {
    const report = { total_cost: 12.5, currency: "CNY" };

    expect(costReportFromResponse({ data: report })).toBe(report);
    expect(costReportFromResponse({})).toBeNull();
    expect(costReportFromResponse(null, { total_cost: 0 })).toEqual({
      total_cost: 0,
    });
  });
});
