import { describe, expect, it } from "vitest";
import {
  tkgAddedFromResponse,
  tkgConflictsFromResponse,
  tkgStatsFromResponse,
} from "../utils/editorNarrativeTools";

describe("editor narrative TKG utils", () => {
  it("normalizes TKG responses", () => {
    const stats = { nodes: 3 };
    const conflicts = [{ id: "conflict-1" }];

    expect(tkgStatsFromResponse({ data: stats })).toEqual(stats);
    expect(tkgStatsFromResponse(stats)).toBeNull();
    expect(tkgConflictsFromResponse({ data: { conflicts } })).toEqual(
      conflicts,
    );
    expect(tkgConflictsFromResponse({ conflicts })).toEqual(conflicts);
    expect(tkgAddedFromResponse({ data: { added: 2 } })).toBe(2);
    expect(tkgAddedFromResponse({ added: 3 })).toBe(3);
    expect(tkgAddedFromResponse(null)).toBe(0);
  });
});
