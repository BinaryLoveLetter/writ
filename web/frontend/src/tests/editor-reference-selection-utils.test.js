import { describe, expect, it } from "vitest";
import { nextSelectedReferenceIds } from "../utils/editorReferences";

describe("editor reference selection utils", () => {
  it("toggles selected references with a max selection guard", () => {
    expect(nextSelectedReferenceIds({ selectedIds: [1, 2], refId: 2 })).toEqual(
      {
        selectedIds: [1],
        exceeded: false,
      },
    );
    expect(nextSelectedReferenceIds({ selectedIds: [1, 2], refId: 3 })).toEqual(
      {
        selectedIds: [1, 2, 3],
        exceeded: false,
      },
    );
    expect(
      nextSelectedReferenceIds({ selectedIds: [1, 2, 3], refId: 4 }),
    ).toEqual({
      selectedIds: [1, 2, 3],
      exceeded: true,
    });
  });
});
