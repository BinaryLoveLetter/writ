import { describe, expect, it } from "vitest";
import { taskCenterResponseData } from "../utils/taskCenter";

describe("taskCenter direct response utils", () => {
  it("normalizes direct response payloads", () => {
    const payload = { value: 1 };

    expect(taskCenterResponseData(payload)).toBe(payload);
  });
});
