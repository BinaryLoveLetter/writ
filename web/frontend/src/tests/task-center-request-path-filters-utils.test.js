import { describe, expect, it } from "vitest";
import { buildTaskEventsRequestPath } from "../utils/taskCenter";

describe("taskCenter request path filter utils", () => {
  it("builds filtered task event request paths in stable order", () => {
    expect(
      buildTaskEventsRequestPath({
        novelId: "novel-1",
        offset: 12,
        timeRange: "24h",
        taskType: "low_score_revision_batch",
        severity: "error",
        eventType: "revision_item_failed",
      }),
    ).toBe(
      "/generator/task-events?novel_id=novel-1&limit=6&offset=12&task_type=low_score_revision_batch&severity=error&event_type=revision_item_failed&time_range=24h",
    );
  });
});
