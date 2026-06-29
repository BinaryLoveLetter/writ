import { describe, expect, it } from "vitest";
import { filterContextEntries } from "../utils/editorContextTools";

describe("editorContextTools utils", () => {
  it("filters usable context preview entries", () => {
    expect(
      filterContextEntries({
        success: "true",
        synopsis: "故事梗概",
        empty: "   ",
        objectValue: { ignored: true },
        style: "冷峻克制",
      }),
    ).toEqual({
      synopsis: "故事梗概",
      style: "冷峻克制",
    });

    expect(filterContextEntries({ success: "true", empty: "" })).toBeNull();
    expect(filterContextEntries(null)).toBeNull();
    expect(filterContextEntries(["数组不是上下文对象"])).toBeNull();
  });
});
