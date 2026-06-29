import { describe, expect, it } from "vitest";
import {
  actionableSelfCheckItems,
  visibleInterventionChapters,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView", () => {
  it("sorts intervention chapters and filters self-check items", () => {
    expect(
      visibleInterventionChapters([
        { id: 1, priority: "ready" },
        { id: 2, priority: "blocker" },
        { id: 3, priority: "warning" },
      ]).map((item) => item.id),
    ).toEqual([2, 3, 1]);

    expect(
      actionableSelfCheckItems({
        chapters: [
          { chapter_number: 1, status: "ok" },
          { chapter_number: 2, status: "missing" },
        ],
      }),
    ).toEqual([{ chapter_number: 2, status: "missing" }]);
  });
});
