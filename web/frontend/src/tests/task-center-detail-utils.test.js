import { describe, expect, it } from "vitest";
import { taskDetailKey } from "../utils/taskCenter";

describe("taskCenter detail utils", () => {
  it("builds task detail keys", () => {
    const task = {
      task_type: "low_score_revision_batch",
      task_id: "batch id/1",
    };

    expect(taskDetailKey(task)).toBe("low_score_revision_batch:batch id/1");
  });
});
