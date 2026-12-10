import { describe, expect, it } from "vitest";
import { quickNovelPayload, resetQuickNovel } from "../utils/dashboardView";

describe("dashboardView quick novel utils", () => {
  it("builds and resets quick novel payloads", () => {
    expect(
      quickNovelPayload({
        title: "  星河旧梦  ",
        author: "  作者  ",
        genres: ["科幻", "悬疑"],
      }),
    ).toEqual({
      title: "星河旧梦",
      author: "作者",
      genre: "科幻,悬疑",
      description: "",
    });

    expect(
      quickNovelPayload({
        title: "无名书",
        author: "   ",
        genres: [],
      }),
    ).toMatchObject({ author: "匿名", genre: "" });
    expect(resetQuickNovel()).toEqual({ title: "", author: "", genres: [] });
  });
});
