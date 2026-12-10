import { describe, expect, it } from "vitest";
import { directorResultFromResponse } from "../utils/editorAiActions";

describe("editor AI director response utils", () => {
  it("normalizes director response payloads", () => {
    expect(
      directorResultFromResponse({ data: { expanded_text: "扩展内容" } }),
    ).toEqual({ expanded_text: "扩展内容" });
  });
});
