import { describe, expect, it } from "vitest";
import { relationshipGraphFromResponse } from "../utils/charactersPage";

describe("charactersPage relationship response utils", () => {
  it("normalizes relationship graph responses", () => {
    expect(
      relationshipGraphFromResponse({
        data: {
          nodes: [{ id: "char-1" }],
          links: [{ source: "char-1", target: "char-2" }],
        },
      }),
    ).toEqual({
      nodes: [{ id: "char-1" }],
      links: [{ source: "char-1", target: "char-2" }],
    });

    expect(relationshipGraphFromResponse({})).toEqual({
      nodes: [],
      links: [],
    });
  });
});
