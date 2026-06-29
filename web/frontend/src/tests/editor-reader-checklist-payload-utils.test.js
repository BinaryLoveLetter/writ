import { describe, expect, it } from "vitest";
import {
  checklistCheckPayload,
  checklistGeneratePayload,
} from "../utils/editorReaderTools";

describe("editor reader checklist payload utils", () => {
  it("builds checklist generate payloads", () => {
    expect(checklistGeneratePayload("novel-1", 7)).toEqual({
      novel_id: "novel-1",
      chapter_number: 7,
    });
    expect(checklistGeneratePayload("novel-1")).toEqual({
      novel_id: "novel-1",
      chapter_number: 1,
    });
  });

  it("builds checklist check payloads with nullable empty lists", () => {
    expect(checklistCheckPayload("novel-1", 3, ["检查节奏"])).toEqual({
      novel_id: "novel-1",
      chapter_number: 3,
      checklist: ["检查节奏"],
    });
    expect(checklistCheckPayload("novel-1", 3, [])).toEqual({
      novel_id: "novel-1",
      chapter_number: 3,
      checklist: null,
    });
  });
});
