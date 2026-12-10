import { describe, expect, it } from "vitest";
import { chaptersFromResponse } from "../utils/referencePreview";

describe("referencePreview chapters response utils", () => {
  it("normalizes chapter lists", () => {
    const chapters = [{ title: "第一章" }];

    expect(chaptersFromResponse({ data: { chapters } })).toEqual(chapters);
    expect(chaptersFromResponse({ chapters })).toEqual(chapters);
  });
});
