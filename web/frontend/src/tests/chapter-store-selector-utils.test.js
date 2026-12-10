import { describe, expect, it } from "vitest";
import {
  chapterFromResponse,
  chaptersFromResponse,
} from "../utils/chapterStoreData";

describe("chapterStoreData selector utils", () => {
  it("normalizes chapter lists", () => {
    const chapters = [{ id: "chapter-1", title: "第一章" }];

    expect(chaptersFromResponse({ data: chapters })).toEqual(chapters);
    expect(chaptersFromResponse(chapters)).toEqual(chapters);
    expect(chaptersFromResponse({ data: { items: chapters } })).toEqual([]);
  });

  it("normalizes single chapter payloads", () => {
    const chapter = { id: "chapter-1", title: "第一章" };

    expect(chapterFromResponse({ data: chapter })).toEqual(chapter);
  });
});
