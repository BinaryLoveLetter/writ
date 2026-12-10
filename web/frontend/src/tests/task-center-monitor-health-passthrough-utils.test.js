import { describe, expect, it } from "vitest";
import { monitorHealthStatus } from "../utils/taskCenter";

describe("taskCenter monitor health passthrough utils", () => {
  it("uses monitor summary health when present", () => {
    const monitorSummary = {
      health: { level: "error", label: "需要处理", message: "异常任务" },
    };

    expect(monitorHealthStatus(monitorSummary)).toBe(monitorSummary.health);
  });
});
