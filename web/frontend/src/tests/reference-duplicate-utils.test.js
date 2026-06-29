import { describe, expect, it } from "vitest";
import {
  defaultDuplicateSelection,
  duplicateGroupsFromData,
  duplicateStatsFromData,
} from "../utils/referenceMaintenance";

describe("reference duplicate utils", () => {
  it("extracts duplicate scan data and default selections", () => {
    const groups = [
      {
        match_type: "content_exact",
        items: [{ id: "keep-1" }, { id: "remove-1" }],
      },
      {
        match_type: "title_exact",
        items: [{ id: "keep-2" }, { id: "remove-2" }, { id: "remove-3" }],
      },
      {
        match_type: "content_similar",
        items: [{ id: "manual-1" }, { id: "manual-2" }],
      },
    ];
    const stats = { content_exact_groups: 1 };

    expect(
      duplicateGroupsFromData({ duplicate_groups: groups, stats }),
    ).toEqual(groups);
    expect(duplicateStatsFromData({ duplicate_groups: groups, stats })).toBe(
      stats,
    );
    expect(defaultDuplicateSelection(groups)).toEqual([
      "remove-1",
      "remove-2",
      "remove-3",
    ]);
  });
});
