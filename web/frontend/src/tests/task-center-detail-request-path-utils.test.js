import { describe, expect, it } from "vitest";
import { taskDetailRequestPath } from "../utils/taskCenter";

describe("taskCenter detail request path utils", () => {
  it("builds encoded task detail request paths", () => {
    const task = {
      task_type: "low_score_revision_batch",
      task_id: "batch id/1",
    };

    expect(taskDetailRequestPath(task)).toBe(
      "/generator/task-snapshots/low_score_revision_batch/batch%20id%2F1",
    );
  });
});
