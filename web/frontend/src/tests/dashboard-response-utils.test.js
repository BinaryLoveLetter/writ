import { describe, expect, it } from "vitest";
import { dashboardResponseData } from "../utils/dashboardView";

describe("dashboardView response utils", () => {
  it("normalizes dashboard responses", () => {
    expect(dashboardResponseData({ data: [{ id: "novel-1" }] })).toEqual([
      { id: "novel-1" },
    ]);
    expect(dashboardResponseData(null, [])).toEqual([]);
  });
});
