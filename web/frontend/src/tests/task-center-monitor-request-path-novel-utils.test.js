import { describe, expect, it } from "vitest";
import { buildTaskMonitorRequestPath } from "../utils/taskCenter";

describe("taskCenter monitor request path novel utils", () => {
  it("builds novel scoped task monitor request paths", () => {
    expect(buildTaskMonitorRequestPath({ novelId: "novel-1" })).toBe(
      "/generator/task-monitor?novel_id=novel-1",
    );
  });
});
