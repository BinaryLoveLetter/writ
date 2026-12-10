import { describe, expect, it } from "vitest";
import { normalizeTasksPayload } from "../utils/taskCenter";

describe("taskCenter task items payload utils", () => {
  it("normalizes task payload items envelopes", () => {
    expect(
      normalizeTasksPayload({
        items: [
          {
            task_id: "revision-1",
            task_type: "low_score_revision_batch",
            status: "running",
            summary: { total_items: 2, failed_count: 1 },
          },
        ],
      }),
    ).toEqual([
      expect.objectContaining({
        task_id: "revision-1",
        is_done: false,
        total_chapters: 2,
        failed_chapters: 1,
      }),
    ]);
  });
});
