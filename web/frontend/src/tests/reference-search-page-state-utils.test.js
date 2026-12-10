import { describe, expect, it } from "vitest";
import { referencePageStateFromResponse } from "../utils/referenceSearchAndStats";

describe("referenceSearchAndStats page state utils", () => {
  it("normalizes reference page state with pagination", () => {
    expect(
      referencePageStateFromResponse(
        {
          data: {
            items: [{ id: "ref-1" }],
            pagination: { page: 2, total: 12, total_pages: 3 },
          },
        },
        1,
      ),
    ).toEqual({
      items: [{ id: "ref-1" }],
      currentPage: 2,
      totalCount: 12,
      totalPages: 3,
      hasMore: true,
    });

    expect(referencePageStateFromResponse([{ id: "flat-ref" }], 4)).toEqual({
      items: [{ id: "flat-ref" }],
      currentPage: 4,
      totalCount: 0,
      totalPages: 0,
      hasMore: false,
    });
  });
});
