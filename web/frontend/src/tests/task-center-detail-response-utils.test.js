import { describe, expect, it } from "vitest";
import { taskDetailResponseData } from "../utils/taskCenter";

describe("taskCenter detail response utils", () => {
  it("normalizes nested task detail responses", () => {
    const detail = { task_id: "task-1", status: "failed" };

    expect(taskDetailResponseData({ data: detail })).toBe(detail);
  });
});
