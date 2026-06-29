import { describe, expect, it } from "vitest";
import {
  assignInterventionResponses,
  resetInterventionState,
  resetQueueExecutionState,
  restoredRevisionQueuePreview,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView state helpers", () => {
  it("assigns, resets, and restores intervention state refs", () => {
    const refs = {
      batchRollbackResults: { value: { "rev-1": true } },
      chapters: { value: [] },
      executionResult: { value: { ok: true } },
      queuePreview: { value: { action_type: "all" } },
      revisionApplyResult: { value: { revision_id: "rev-1" } },
      revisionBatchResult: { value: { batch_id: "b1" } },
      revisionDraft: { value: { draft_content: "draft" } },
      rollbackResult: { value: { ok: true } },
      selfCheckPlan: { value: null },
      summary: { value: {} },
    };

    assignInterventionResponses(
      refs,
      { data: { data: { summary: { total: 1 }, chapters: [{ id: 1 }] } } },
      { data: { data: { latest_revision_batch: { batch_id: "b1" } } } },
    );
    expect(refs.summary.value).toEqual({ total: 1 });
    expect(refs.chapters.value).toEqual([{ id: 1 }]);
    expect(refs.selfCheckPlan.value.latest_revision_batch.batch_id).toBe("b1");

    resetQueueExecutionState(refs);
    expect(refs.revisionDraft.value).toBeNull();
    expect(refs.batchRollbackResults.value).toEqual({});

    resetInterventionState(refs);
    expect(refs.summary.value).toEqual({});
    expect(refs.chapters.value).toEqual([]);
    expect(refs.queuePreview.value).toBeNull();

    expect(
      restoredRevisionQueuePreview({
        summary: { total_items: 2, estimated_llm_calls: 4 },
      }),
    ).toEqual({
      action_type: "revise_low_score_chapters",
      summary: { total_items: 2, estimated_total_llm_calls: 4 },
      items: [],
    });
  });
});
