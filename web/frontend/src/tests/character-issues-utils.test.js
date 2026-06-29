import { describe, expect, it } from "vitest";
import { issueChapters } from "../utils/characterIssuesView";

describe("characterIssuesView", () => {
  it("filters issue chapters", () => {
    const issue = { type: "name_title_confusion" };
    const chapter = {
      chapter_number: 3,
      has_issues: true,
      issues: [{ type: "other" }, issue],
    };

    expect(
      issueChapters([
        chapter,
        { chapter_number: 4, has_issues: false, issues: [] },
      ]),
    ).toEqual([{ ...chapter, _expanded: false }]);
  });
});
