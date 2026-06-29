import { describe, expect, it } from "vitest";
import { contextPreviewResponseData } from "../utils/editorContextTools";

describe("editor context response utils", () => {
  it("normalizes context preview response envelopes", () => {
    const preview = { synopsis: "故事梗概", style: "冷峻克制" };
    const fallback = { fallback: "默认上下文" };

    expect(contextPreviewResponseData({ data: preview })).toBe(preview);
    expect(contextPreviewResponseData(preview)).toBe(preview);
    expect(contextPreviewResponseData({ data: null }, fallback)).toBe(fallback);
    expect(contextPreviewResponseData(null, fallback)).toBe(fallback);
  });
});
