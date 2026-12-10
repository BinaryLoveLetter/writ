import { describe, expect, it } from "vitest";
import { monitorAttentionRows } from "../utils/taskCenter";

describe("taskCenter monitor attention utils", () => {
  it("maps attention items to matching tasks when available", () => {
    const monitorSummary = {
      attention_items: [
        { task_type: "generation", task_id: "task-1", message: "关注" },
        { task_type: "generation", task_id: "missing", message: "缺失" },
      ],
    };
    const tasks = [{ task_type: "generation", task_id: "task-1" }];

    expect(monitorAttentionRows(monitorSummary, tasks)).toEqual([
      { item: monitorSummary.attention_items[0], task: tasks[0] },
      { item: monitorSummary.attention_items[1], task: undefined },
    ]);
  });
});
