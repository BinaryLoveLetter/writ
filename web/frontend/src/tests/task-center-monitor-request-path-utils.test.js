import { describe, expect, it } from "vitest";
import { buildTaskMonitorRequestPath } from "../utils/taskCenter";

describe("taskCenter monitor request path utils", () => {
  it("builds default task monitor request paths", () => {
    expect(buildTaskMonitorRequestPath()).toBe("/generator/task-monitor");
  });
});
