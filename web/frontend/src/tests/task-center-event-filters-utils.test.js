import { describe, expect, it } from "vitest";
import { filterTaskEvents } from "../utils/taskCenter";

describe("taskCenter event filter utils", () => {
  it("filters task events by task type", () => {
    const events = [
      {
        novel_id: "novel-1",
        task_type: "generation",
        severity: "error",
        event_type: "chapter_failed",
      },
      {
        novel_id: "novel-2",
        task_type: "generation",
        severity: "error",
        event_type: "chapter_failed",
      },
      {
        novel_id: "novel-1",
        task_type: "low_score_revision_batch",
        severity: "warning",
        event_type: "revision_item_failed",
      },
    ];

    expect(
      filterTaskEvents(events, {
        taskType: "generation",
      }),
    ).toEqual([events[0], events[1]]);
  });
});
