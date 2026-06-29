import { describe, expect, it } from "vitest";
import {
  previewAppendTextState,
  previewTextState,
} from "../utils/referencePreview";

describe("referencePreview utils", () => {
  it("maps full-text preview state with initial and append fallbacks", () => {
    expect(
      previewTextState({
        text: "全文",
        offset: 20,
        total_length: 100,
        has_more: true,
      }),
    ).toEqual({
      text: "全文",
      offset: 20,
      totalLength: 100,
      hasMore: true,
    });

    expect(previewTextState({})).toEqual({
      text: "暂无内容",
      offset: 0,
      totalLength: 0,
      hasMore: false,
    });
    expect(previewAppendTextState({})).toEqual({
      text: "",
      hasMore: false,
    });
  });
});
