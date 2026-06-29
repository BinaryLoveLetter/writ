import { describe, expect, it } from "vitest";
import { workspaceTaskHint } from "../utils/productWorkspaceView";

describe("productWorkspaceView task action utils", () => {
  it("builds task hints by risk priority", () => {
    expect(workspaceTaskHint({ activeTaskCount: 1 })).toContain("后台任务");
    expect(workspaceTaskHint({ checkpointCount: 1 })).toContain("可恢复断点");
    expect(workspaceTaskHint({ failedTaskCount: 1 })).toContain("异常任务");
    expect(workspaceTaskHint()).toBe("当前作品暂无后台任务风险。");
  });
});
