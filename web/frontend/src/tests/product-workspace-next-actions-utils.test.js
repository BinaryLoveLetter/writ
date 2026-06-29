import { describe, expect, it } from "vitest";
import { workspaceNextActions } from "../utils/productWorkspaceView";

describe("productWorkspaceView next action utils", () => {
  it("builds next workspace actions from checkpoints and readiness", () => {
    expect(workspaceNextActions({ checkpointCount: 1 })[0]).toMatchObject({
      event: "open-tasks",
      label: "恢复断点",
      description: "继续未完成生成",
    });
    expect(
      workspaceNextActions({ readiness: { passed: true } })[1],
    ).toMatchObject({
      event: "open-readiness",
      label: "复核发布",
      description: "查看导出前结果",
    });
  });
});
