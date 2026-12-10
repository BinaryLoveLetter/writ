import { describe, expect, it } from "vitest";
import { filterTaskEvents } from "../utils/taskCenter";

describe("taskCenter event type filter utils", () => {
  it("filters task events by event type", () => {
    const events = [
      {
        task_type: "generation",
        severity: "error",
        event_type: "chapter_failed",
      },
      {
        task_type: "generation",
        severity: "info",
        event_type: "chapter_started",
      },
      {
        task_type: "low_score_revision_batch",
        severity: "error",
        event_type: "chapter_failed",
      },
    ];

    expect(filterTaskEvents(events, { eventType: "chapter_failed" })).toEqual([
      events[0],
      events[2],
    ]);
  });
});
