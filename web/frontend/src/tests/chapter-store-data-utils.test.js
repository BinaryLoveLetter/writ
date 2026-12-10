import { describe, expect, it } from "vitest";
import { chapterStoreResponseData } from "../utils/chapterStoreData";

describe("chapterStoreData", () => {
  it("normalizes chapter response payloads", () => {
    const chapter = { id: "chapter-1", title: "第一章" };
    const fallback = { id: "fallback" };

    expect(chapterStoreResponseData({ data: chapter })).toBe(chapter);
    expect(chapterStoreResponseData(null, fallback)).toBe(fallback);
  });
});
