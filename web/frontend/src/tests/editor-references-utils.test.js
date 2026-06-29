import { describe, expect, it } from "vitest";
import {
  hasUsableStyleNotes,
  referencesWithStyleNotes,
} from "../utils/editorReferences";

describe("editorReferences utils", () => {
  it("keeps only references with usable style notes", () => {
    const styled = {
      id: 1,
      style_notes: JSON.stringify({ rhythm: "快慢交替" }),
    };
    const invalid = { id: 2, style_notes: "{bad json" };
    const empty = {
      id: 3,
      style_notes: JSON.stringify({ unrelated: true }),
    };

    expect(hasUsableStyleNotes(styled)).toBe(true);
    expect(hasUsableStyleNotes(invalid)).toBe(false);
    expect(referencesWithStyleNotes([styled, invalid, empty])).toEqual([
      styled,
    ]);
  });
});
