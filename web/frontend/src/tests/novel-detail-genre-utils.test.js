import { describe, expect, it } from "vitest";
import { genreArrayFromNovel } from "../utils/novelDetailData";

describe("novel detail genre utils", () => {
  it("normalizes novel genre strings into arrays", () => {
    expect(genreArrayFromNovel({ genre: "  玄幻, 悬疑 ,, 科幻 " })).toEqual([
      "玄幻",
      "悬疑",
      "科幻",
    ]);
    expect(genreArrayFromNovel({ genre: "" })).toEqual([]);
    expect(genreArrayFromNovel({ genre: ["玄幻"] })).toEqual([]);
  });
});
