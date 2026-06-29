import { describe, expect, it } from "vitest";
import {
  createNovelPayload,
  variantRequestPayload,
  variantsFromResponse,
} from "../utils/novelDialogs";

describe("novelDialogs variant utils", () => {
  it("builds variant request payloads and normalizes variant responses", () => {
    const variants = [{ variant_id: "variant-1", variant_name: "记忆交易" }];

    expect(
      variantRequestPayload({
        title: "星河旧梦",
        genres: ["科幻", "悬疑"],
      }),
    ).toEqual({
      title: "星河旧梦",
      genre: "科幻,悬疑",
      description: "",
    });

    expect(variantsFromResponse({ data: { variants } })).toEqual(variants);
    expect(variantsFromResponse({ variants })).toEqual(variants);
    expect(variantsFromResponse(null)).toEqual([]);
  });

  it("adds selected variant details to create payloads", () => {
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
      {
        variant_name: "失落档案",
        core_concept: "记忆交易",
        main_conflict: "身份被篡改",
        protagonist_type: "调查员",
        story_arc: "追查真相",
        hook: "第一章收到自己的死亡证明",
        unique_element: "梦境账本",
        tone: "悬疑",
      },
    );

    expect(payload.description).toContain("失落档案");
    expect(payload.description).toContain("梦境账本");
    expect(payload.writing_style).toBe("冷峻");
  });
});
