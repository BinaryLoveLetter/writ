import { describe, expect, it } from "vitest";
import { contextPreviewFromResponse } from "../utils/editorContextTools";

describe("editor context preview state utils", () => {
  it("derives context preview state from wrapped and flat responses", () => {
    const preview = { synopsis: "故事梗概" };

    expect(contextPreviewFromResponse({ data: preview })).toEqual(preview);
    expect(contextPreviewFromResponse(preview)).toEqual(preview);
    expect(
      contextPreviewFromResponse({ data: { success: "true" } }),
    ).toBeNull();
  });
});
