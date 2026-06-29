import { describe, expect, it } from "vitest";
import { issueDraftKey } from "../utils/characterIssuesView";

describe("characterIssuesView draft key helpers", () => {
  it("builds draft keys from issue positions", () => {
    const issue = { type: "name_title_confusion" };
    const chapter = {
      chapter_number: 3,
      issues: [{ type: "other" }, issue],
    };

    expect(issueDraftKey(chapter, issue)).toBe("3-1");
  });
});
