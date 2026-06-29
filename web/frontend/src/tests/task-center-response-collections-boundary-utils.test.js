import { describe, expect, it } from "vitest";
import { tasksFromResponse } from "../utils/taskCenter";

describe("taskCenter response collection boundary utils", () => {
  it("derives task collections from flat item responses", () => {
    const task = {
      task_id: "task-1",
      status: "running",
      summary: { total_chapters: 2, completed_chapters: 1 },
    };

    expect(tasksFromResponse({ items: [task] })).toEqual([
      expect.objectContaining({ task_id: "task-1" }),
    ]);
  });

  it("falls back to an empty task collection for null responses", () => {
    expect(tasksFromResponse(null)).toEqual([]);
  });
});
