import { describe, expect, it } from "vitest";
import { filterTaskEvents } from "../utils/taskCenter";

describe("taskCenter event novel filter utils", () => {
  it("filters task events by novel id", () => {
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
        task_type: "generation",
        severity: "info",
        event_type: "chapter_started",
      },
    ];

    expect(filterTaskEvents(events, { novelId: "novel-1" })).toEqual([
      events[0],
      events[2],
    ]);
  });
});
