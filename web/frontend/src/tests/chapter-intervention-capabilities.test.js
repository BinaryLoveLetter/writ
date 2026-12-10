import { describe, expect, it } from "vitest";
import {
  canApplyRevisionDraftResult,
  canCancelRevisionBatchResult,
  canCreateRevisionDraftFromQueue,
  canExecuteQueuePreview,
  canExecuteRevisionBatchFromQueue,
  canResumeRevisionBatchResult,
  canRetryRevisionBatchResult,
  canRollbackRevisionResult,
  estimatedQueueLlmCalls,
  revisionApplyStatusLabel,
  revisionBatchStartLimit,
  revisionDraftPreviewText,
  revisionDraftTarget,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView capability utils", () => {
  it("derives queue and revision capabilities from plain payloads", () => {
    const queue = {
      action_type: "revise_low_score_chapters",
      summary: {
        estimated_llm_calls: 2,
        estimated_revision_llm_calls: 3,
        revision_count: 2,
      },
      items: [
        { chapter_number: 1, llm_required_for_next_step: true },
        { chapter_number: 2, requires_revision: true },
      ],
    };

    expect(canExecuteQueuePreview(queue)).toBe(true);
    expect(canCreateRevisionDraftFromQueue(queue)).toBe(true);
    expect(canExecuteRevisionBatchFromQueue(queue)).toBe(true);
    expect(estimatedQueueLlmCalls(queue)).toBe(5);
    expect(revisionDraftTarget(queue)).toEqual({
      chapter_number: 2,
      requires_revision: true,
    });
    expect(revisionBatchStartLimit(queue)).toBe(2);
  });

  it("derives revision and batch controls from result payloads", () => {
    expect(
      canApplyRevisionDraftResult(
        { chapter_number: 1, draft_content: "新版正文" },
        null,
      ),
    ).toBe(true);
    expect(
      canRollbackRevisionResult(
        { revision_id: "rev-1", rollback_available: true },
        null,
      ),
    ).toBe(true);
    expect(
      revisionDraftPreviewText({ draft_content: "x".repeat(181) }),
    ).toHaveLength(183);
    expect(revisionApplyStatusLabel({ passed_after_apply: true })).toBe(
      "复检通过",
    );
    expect(revisionApplyStatusLabel({ self_check_status: "failed" })).toBe(
      "复检失败",
    );
    expect(
      canCancelRevisionBatchResult({ batch_id: "b1", status: "running" }),
    ).toBe(true);
    expect(
      canRetryRevisionBatchResult({
        batch_id: "b1",
        status: "completed_with_issues",
        summary: { failed_count: 1 },
      }),
    ).toBe(true);
    expect(
      canResumeRevisionBatchResult({
        batch_id: "b1",
        recoverable: true,
        status: "pending",
      }),
    ).toBe(true);
  });
});
