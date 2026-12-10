import { describe, expect, it } from "vitest";
import { referencesFromSmartSearch } from "../utils/editorReferences";

describe("editor reference search response utils", () => {
  it("normalizes smart search responses with a fallback", () => {
    const refs = [{ id: 1, title: "星港旧事" }];

    expect(referencesFromSmartSearch({ data: refs })).toBe(refs);
    expect(referencesFromSmartSearch({}, ["fallback"])).toEqual(["fallback"]);
  });
});
