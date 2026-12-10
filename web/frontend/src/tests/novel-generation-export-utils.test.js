import { describe, expect, it } from "vitest";
import {
  charactersInfo,
  generatedChapterContentFromResponse,
  nextChapterNumber,
  novelGenerationResponseData,
} from "../utils/novelGenerationExport";

describe("novelGenerationExport utils", () => {
  it("normalizes generation response content", () => {
    expect(novelGenerationResponseData({ data: { content: "正文" } })).toEqual({
      content: "正文",
    });
    expect(generatedChapterContentFromResponse({ content: "正文" })).toBe(
      "正文",
    );
    expect(generatedChapterContentFromResponse(null)).toBe("");
  });

  it("builds character info and next chapter numbers", () => {
    expect(
      charactersInfo([
        { name: "林舟", role: "主角", description: "调查员" },
        { name: "沈砚", role: "盟友" },
      ]),
    ).toBe("林舟(主角): 调查员; 沈砚(盟友): ");

    expect(nextChapterNumber([{ id: 1 }, { id: 2 }])).toBe(3);
    expect(nextChapterNumber()).toBe(1);
  });
});
