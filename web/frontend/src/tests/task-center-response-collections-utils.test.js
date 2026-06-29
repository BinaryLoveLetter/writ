import { describe, expect, it } from "vitest";
import { tasksFromResponse } from "../utils/taskCenter";

describe("taskCenter response collection utils", () => {
  it("derives task collections from nested data responses", () => {
    const task = {
      task_id: "task-1",
      status: "running",
      summary: { total_chapters: 2, completed_chapters: 1 },
    };

    expect(tasksFromResponse({ data: [task] })).toEqual([
      expect.objectContaining({
        task_id: "task-1",
        completed_chapters: 1,
        total_chapters: 2,
      }),
    ]);
  });
});
