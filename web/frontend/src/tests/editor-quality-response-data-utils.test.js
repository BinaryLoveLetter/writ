import { describe, expect, it } from "vitest";
import { qualityResponseData } from "../utils/editorQualityTools";

describe("editor quality response data utils", () => {
  it("normalizes quality response objects", () => {
    const detection = { ai_probability: 0.321, is_ai: true };

    expect(qualityResponseData({ data: detection })).toEqual(detection);
    expect(qualityResponseData(detection)).toEqual(detection);
    expect(qualityResponseData(null, { ai_probability: 0 })).toEqual({
      ai_probability: 0,
    });
  });
});
