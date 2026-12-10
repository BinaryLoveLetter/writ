import { describe, expect, it } from "vitest";
import { filterTaskEvents } from "../utils/taskCenter";

describe("taskCenter event severity filter utils", () => {
  it("filters task events by severity", () => {
    const events = [
      {
        task_type: "generation",
        severity: "error",
        event_type: "chapter_failed",
      },
      {
        task_type: "generation",
        severity: "warning",
        event_type: "chapter_warning",
      },
      {
        task_type: "low_score_revision_batch",
        severity: "error",
        event_type: "revision_item_failed",
      },
    ];

    expect(filterTaskEvents(events, { severity: "error" })).toEqual([
      events[0],
      events[2],
    ]);
  });
});
