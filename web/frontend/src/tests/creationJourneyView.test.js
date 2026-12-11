import { describe, expect, it } from "vitest";
import {
  normalizeWorkflowPayload,
  workflowCompletion,
  workflowStatusLabel,
} from "../utils/creationJourneyView";

describe("creationJourneyView", () => {
  it("normalizes workflow response", () => {
    const workflow = normalizeWorkflowPayload({
      data: {
        novel_id: "novel-1",
        primary_action: { label: "继续" },
        workflow_steps: [{ key: "novel_setup", status: "complete" }],
        workflow_blocked_reason: "有阻断",
      },
    });

    expect(workflow.novelId).toBe("novel-1");
    expect(workflow.primaryAction.label).toBe("继续");
    expect(workflow.steps[0]).toMatchObject({
      key: "novel_setup",
      status: "complete",
      derivedStatus: "complete",
    });
    expect(workflow.blockedReason).toBe("有阻断");
  });

  it("counts completion and maps status labels", () => {
    const workflow = normalizeWorkflowPayload({
      steps: [
        { key: "one", status: "complete" },
        { key: "two", status: "skipped" },
        { key: "three", status: "pending" },
      ],
    });

    expect(workflowCompletion(workflow)).toEqual({
      completed: 1,
      skipped: 1,
      total: 3,
    });
    expect(workflowStatusLabel("blocked")).toBe("被阻断");
  });
});
