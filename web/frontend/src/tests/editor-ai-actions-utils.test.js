import { describe, expect, it } from "vitest";
import { aiActionResponseData } from "../utils/editorAiActions";

describe("editorAiActions utils", () => {
  it("normalizes common AI response data", () => {
    expect(aiActionResponseData({ data: { content: "正文" } })).toEqual({
      content: "正文",
    });
    expect(aiActionResponseData({ content: "正文" })).toEqual({
      content: "正文",
    });
    expect(aiActionResponseData(null, { content: "" })).toEqual({
      content: "",
    });
  });
});
