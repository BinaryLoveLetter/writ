import { describe, expect, it } from "vitest";
import { novelDetailResponseData } from "../utils/novelDetailData";

describe("novelDetailData response utils", () => {
  it("normalizes detail response data", () => {
    expect(novelDetailResponseData({ data: { overall_health: 88 } })).toEqual({
      overall_health: 88,
    });
    expect(novelDetailResponseData({ overall_health: 70 })).toEqual({
      overall_health: 70,
    });
    expect(novelDetailResponseData(null, { overall_health: 0 })).toEqual({
      overall_health: 0,
    });
  });
});
