import { describe, expect, it } from "vitest";
import { settledQualityResponseData } from "../utils/editorQualityTools";

describe("editor quality settled response utils", () => {
  it("normalizes fulfilled quality responses from settled promises", () => {
    const slop = { slop_score: 3 };

    expect(
      settledQualityResponseData({
        status: "fulfilled",
        value: { data: { data: slop } },
      }),
    ).toBe(slop);
    expect(
      settledQualityResponseData({
        status: "fulfilled",
        value: { data: slop },
      }),
    ).toBe(slop);
    expect(
      settledQualityResponseData({ status: "rejected", reason: "失败" }),
    ).toBeNull();
    expect(settledQualityResponseData(null, { fallback: true })).toEqual({
      fallback: true,
    });
  });
});
