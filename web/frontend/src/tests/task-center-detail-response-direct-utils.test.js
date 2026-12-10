import { describe, expect, it } from "vitest";
import { taskDetailResponseData } from "../utils/taskCenter";

describe("taskCenter direct detail response utils", () => {
  it("normalizes direct task detail responses", () => {
    const detail = { task_id: "task-1", status: "failed" };

    expect(taskDetailResponseData(detail)).toBe(detail);
  });
});
