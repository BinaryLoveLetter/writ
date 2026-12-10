import { describe, expect, it } from "vitest";
import { expansionDataFromResponse } from "../utils/editorAiActions";

describe("editor AI expansion response utils", () => {
  it("normalizes expansion response payloads", () => {
    expect(expansionDataFromResponse({ expanded_text: "扩写内容" })).toEqual({
      expanded_text: "扩写内容",
    });
  });
});
