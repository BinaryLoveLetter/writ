import { describe, expect, it } from "vitest";
import { expandSelectionPayload } from "../utils/editorAiActions";

describe("editor AI expansion payload utils", () => {
  it("builds expansion payloads", () => {
    expect(expandSelectionPayload("novel-1", "选中文本", "detail")).toEqual({
      novel_id: "novel-1",
      selected_text: "选中文本",
      expand_type: "detail",
    });
  });
});
