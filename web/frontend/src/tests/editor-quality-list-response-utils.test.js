import { describe, expect, it } from "vitest";
import { qualityResponseList } from "../utils/editorQualityTools";

describe("editor quality list response utils", () => {
  it("normalizes chapter response lists", () => {
    const chapters = [{ chapter_number: 1 }, { chapter_number: 2 }];

    expect(qualityResponseList({ data: chapters })).toEqual(chapters);
    expect(qualityResponseList(chapters)).toEqual(chapters);
    expect(qualityResponseList(null)).toEqual([]);
  });
});
