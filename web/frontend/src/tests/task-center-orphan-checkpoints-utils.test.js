import { describe, expect, it } from "vitest";
import { orphanCheckpointsForTasks } from "../utils/taskCenter";

describe("taskCenter orphan checkpoint utils", () => {
  it("derives checkpoints without matching tasks", () => {
    expect(
      orphanCheckpointsForTasks(
        [{ task_id: "task-1" }, { task_id: "orphan" }],
        [{ task_id: "task-1" }],
      ),
    ).toEqual([{ task_id: "orphan" }]);
  });
});
