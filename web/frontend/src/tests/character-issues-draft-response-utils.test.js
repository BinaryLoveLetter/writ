import { describe, expect, it } from "vitest";
import {
  characterIssueApplyResultFromResponse,
  characterIssueDraftFromResponse,
} from "../utils/characterIssuesView";

describe("characterIssuesView draft response utils", () => {
  it("normalizes issue draft responses", () => {
    expect(
      characterIssueDraftFromResponse({
        data: {
          draft_content: "修订草稿",
          original_word_count: 100,
          draft_word_count: 120,
          chapter_number: 1,
          issue_type: "dynamic_state_conflict",
          issue_description: "状态冲突",
        },
      }),
    ).toEqual({
      draft_content: "修订草稿",
      original_word_count: 100,
      draft_word_count: 120,
      chapter_number: 1,
      issue_type: "dynamic_state_conflict",
      issue_description: "状态冲突",
      loading: false,
      error: "",
    });
  });

  it("normalizes issue apply responses", () => {
    expect(
      characterIssueApplyResultFromResponse({
        data: { revision_id: "revision-1" },
      }),
    ).toEqual({ success: true, revision_id: "revision-1" });
  });
});
