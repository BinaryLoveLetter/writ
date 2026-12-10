import { describe, expect, it } from "vitest";
import { tkgExtractPayload } from "../utils/editorNarrativeTools";

describe("editor narrative TKG payload utils", () => {
  it("builds TKG extract payloads", () => {
    expect(tkgExtractPayload("novel-1", 8)).toEqual({
      novel_id: "novel-1",
      chapter_number: 8,
    });
  });
});
