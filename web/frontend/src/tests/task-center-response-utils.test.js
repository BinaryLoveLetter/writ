import { describe, expect, it } from "vitest";
import { taskCenterResponseData } from "../utils/taskCenter";

describe("taskCenter response utils", () => {
  it("normalizes nested response payloads", () => {
    const payload = { value: 1 };

    expect(taskCenterResponseData({ data: payload })).toBe(payload);
  });
});
