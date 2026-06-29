import { describe, expect, it } from "vitest";
import { checklistResponseData } from "../utils/editorReaderTools";

describe("editor reader checklist response utils", () => {
  it("normalizes checklist response payloads", () => {
    const checklist = ["补足动机", "检查伏笔"];

    expect(checklistResponseData({ data: { checklist } })).toEqual({
      checklist,
    });
    expect(checklistResponseData({ checklist })).toEqual({ checklist });
    expect(checklistResponseData(null, { checklist: [] })).toEqual({
      checklist: [],
    });
  });
});
