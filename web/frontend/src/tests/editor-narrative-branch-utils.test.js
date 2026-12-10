import { describe, expect, it } from "vitest";
import { branchStatusFromResponse } from "../utils/editorNarrativeTools";

describe("editor narrative branch utils", () => {
  it("normalizes branch status responses", () => {
    const status = { active_branch: "A" };

    expect(branchStatusFromResponse({ data: status })).toEqual(status);
    expect(branchStatusFromResponse(status)).toBeNull();
  });
});
