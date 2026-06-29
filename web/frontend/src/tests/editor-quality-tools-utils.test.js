import { describe, expect, it } from "vitest";
import { qualityNestedResult } from "../utils/editorQualityTools";

describe("editorQualityTools utils", () => {
  it("normalizes nested quality results without accepting flat fallback data", () => {
    expect(qualityNestedResult({ data: { slop_score: 12 } })).toEqual({
      slop_score: 12,
    });
    expect(qualityNestedResult({ slop_score: 12 }, null)).toBeNull();
    expect(qualityNestedResult(null, { issues: [] })).toEqual({ issues: [] });
  });
});
