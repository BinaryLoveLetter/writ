import { describe, expect, it } from "vitest";
import { monitorHealthStatus } from "../utils/taskCenter";

describe("taskCenter monitor utils", () => {
  it("uses default health for empty monitor summaries", () => {
    expect(monitorHealthStatus(null)).toEqual({
      level: "ok",
      label: "稳定",
      message: "暂无监控数据",
    });
  });
});
