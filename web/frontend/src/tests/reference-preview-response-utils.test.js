import { describe, expect, it } from "vitest";
import { previewResponseData } from "../utils/referencePreview";

describe("referencePreview response utils", () => {
  it("normalizes preview response payloads", () => {
    expect(previewResponseData({ data: { text: "正文" } })).toEqual({
      text: "正文",
    });
    expect(previewResponseData({ text: "正文" })).toEqual({ text: "正文" });
    expect(previewResponseData(null, { text: "" })).toEqual({ text: "" });
  });
});
