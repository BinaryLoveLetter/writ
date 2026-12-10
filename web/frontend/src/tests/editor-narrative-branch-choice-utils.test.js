import { describe, expect, it } from "vitest";
import { branchChoicesFromResponse } from "../utils/editorNarrativeTools";

describe("editor narrative branch choice utils", () => {
  it("normalizes branch choices", () => {
    const choices = [{ choice_id: "choice-1" }];

    expect(branchChoicesFromResponse({ data: { choices } })).toEqual(choices);
    expect(branchChoicesFromResponse({ choices })).toEqual(choices);
  });
});
