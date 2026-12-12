import { describe, expect, it } from "vitest";
import {
  hiddenFinishedTaskCount,
  taskVisibleInOverview,
  visibleTasksForOverview,
} from "../utils/taskCenter";

describe("task history visibility", () => {
  it("keeps active and actionable terminal tasks visible by default", () => {
    const tasks = [
      { task_id: "active", is_done: false },
      { task_id: "clean", is_done: true },
      { task_id: "failed", is_done: true, failed_chapters: 1 },
    ];

    expect(
      tasks.filter(taskVisibleInOverview).map((task) => task.task_id),
    ).toEqual(["active", "failed"]);
    expect(hiddenFinishedTaskCount(tasks)).toBe(1);
    expect(
      visibleTasksForOverview(tasks, true).map((task) => task.task_id),
    ).toEqual(["active", "clean", "failed"]);
  });
});
