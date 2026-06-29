import { describe, expect, it } from "vitest";
import { createNovelPayload, updateNovelPayload } from "../utils/novelDialogs";

describe("novelDialogs payload utils", () => {
  it("builds create payloads with quick setup", () => {
    const payload = createNovelPayload(
      {
        title: "星河旧梦",
        author: "作者",
        genres: ["科幻", "悬疑"],
      },
      {
        recommended_writing_style: "冷峻",
        recommended_plot_structure: "三幕式",
        recommended_thrill_density: "高",
        world_setting: "近未来",
      },
    );

    expect(payload).toMatchObject({
      title: "星河旧梦",
      author: "作者",
      genre: "科幻,悬疑",
      writing_style: "冷峻",
      plot_structure: "三幕式",
      thrill_density: "高",
      world_setting: "近未来",
    });
    expect(payload.genres).toBeUndefined();
  });

  it("builds update payloads without transient genres", () => {
    expect(
      updateNovelPayload({
        id: "novel-1",
        title: "标题",
        genres: ["现实", "历史"],
      }),
    ).toEqual({
      id: "novel-1",
      title: "标题",
      genre: "现实,历史",
    });
  });
});
