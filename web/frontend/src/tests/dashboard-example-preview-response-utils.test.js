import { describe, expect, it } from "vitest";
import { examplePreviewData } from "../utils/dashboardView";

describe("dashboardView example preview response utils", () => {
  it("normalizes example preview responses", () => {
    expect(examplePreviewData({ data: { novels: 1 } })).toEqual({
      novels: 1,
    });
  });
});
