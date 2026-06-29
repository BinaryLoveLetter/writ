import { describe, expect, it } from "vitest";
import {
  operationActionEvent,
  operationActionHint,
  operationActionTitle,
} from "../utils/productWorkspaceView";

describe("productWorkspaceView operation action utils", () => {
  it("maps operation actions with fallbacks", () => {
    expect(operationActionTitle({ code: "inspect_background_tasks" })).toBe(
      "处理任务",
    );
    expect(
      operationActionHint({ code: "repair_semantic_retrieval_dependencies" }),
    ).toBe("打开参考资料诊断");
    expect(operationActionTitle({ code: "unknown" })).toBe("查看详情");
    expect(operationActionHint({ code: "unknown" })).toBe("打开作品");
    expect(operationActionEvent({ code: "inspect_background_tasks" })).toBe(
      "open-tasks",
    );
    expect(operationActionEvent({ code: "review_publish_readiness" })).toBe(
      "open-readiness",
    );
    expect(
      operationActionEvent({ code: "repair_semantic_retrieval_dependencies" }),
    ).toBe("open-references");
    expect(
      operationActionEvent({ code: "review_narrative_context_readiness" }),
    ).toBe("open-narrative");
    expect(operationActionEvent({ code: "unknown" })).toBe("open-novel");
  });
});
