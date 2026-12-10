import { describe, expect, it } from "vitest";
import {
  outlineTextForChapterFromResponse,
  outlinesFromResponse,
} from "../utils/novelChapterOutlines";

describe("novelChapterOutlines response utils", () => {
  it("normalizes outline response payloads", () => {
    const outlines = [{ chapter_number: 2, title: "暗线浮现" }];

    expect(outlinesFromResponse({ data: outlines })).toBe(outlines);
    expect(outlinesFromResponse(outlines)).toBe(outlines);
    expect(outlinesFromResponse({ data: { items: outlines } })).toEqual([]);
    expect(outlinesFromResponse({}, ["fallback"])).toEqual(["fallback"]);
    expect(outlinesFromResponse(null)).toEqual([]);
  });

  it("extracts outline text for the selected chapter", () => {
    const outlines = [
      { chapter_number: 1, outline: "建立冲突" },
      { chapter_number: 2, outline: "暗线浮现" },
    ];

    expect(outlineTextForChapterFromResponse({ data: outlines }, 2)).toBe(
      "暗线浮现",
    );
    expect(outlineTextForChapterFromResponse(outlines, 1)).toBe("建立冲突");
    expect(
      outlineTextForChapterFromResponse({ success: false, data: outlines }, 2),
    ).toBe("");
    expect(outlineTextForChapterFromResponse(null, 2)).toBe("");
  });
});
