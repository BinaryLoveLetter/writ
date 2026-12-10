import { describe, expect, it } from "vitest";
import { semanticSearchStateFromResponse } from "../utils/referenceSearchAndStats";

describe("reference semantic search state utils", () => {
  it("normalizes semantic search result state", () => {
    expect(
      semanticSearchStateFromResponse({
        data: [{ id: "ref-1" }, { id: "ref-2" }],
        meta: { degraded_to_keyword: true },
      }),
    ).toEqual({
      references: [{ id: "ref-1" }, { id: "ref-2" }],
      degradedToKeyword: true,
      resultCount: 2,
    });
  });
});
