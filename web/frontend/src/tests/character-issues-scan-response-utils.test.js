import { describe, expect, it } from "vitest";
import { characterIssuesFromResponse } from "../utils/characterIssuesView";

describe("characterIssuesView scan response utils", () => {
  it("normalizes issue scan responses", () => {
    const issue = { type: "dynamic_state_conflict", description: "状态冲突" };
    const scanState = characterIssuesFromResponse({
      data: {
        total_chapters: 3,
        chapters_with_issues: 1,
        chapters_with_critical: 1,
        total_issues: 2,
        chapters: [
          { chapter_number: 1, has_issues: true, issues: [issue] },
          { chapter_number: 2, has_issues: false, issues: [] },
        ],
      },
    });

    expect(scanState.summary).toEqual({
      total_chapters: 3,
      chapters_with_issues: 1,
      chapters_with_critical: 1,
      total_issues: 2,
    });
    expect(scanState.chapters).toEqual([
      {
        chapter_number: 1,
        has_issues: true,
        issues: [issue],
        _expanded: false,
      },
    ]);
  });
});
