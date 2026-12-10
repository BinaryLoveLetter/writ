import { describe, it, expect, beforeEach } from "vitest";
import {
  advanceChapterInterventionTimers,
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueLowScoreInterventions,
  queueRevisionBatchStart,
  queueRevisionBatchStatus,
  queueRevisionRollback,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
  useChapterInterventionFakeTimers,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel revision batch scenarios", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("starts a low-score revision batch, polls status, and rolls back one batch item", async () => {
    useChapterInterventionFakeTimers();
    queueLowScoreInterventions();
    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 0, "low_score");
    queueRevisionBatchStart();
    queueRevisionBatchStatus();
    queueInterventions();
    queueRevisionRollback(1);
    queueInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-batch/start",
      {
        limit: 2,
        confirm_llm: true,
        max_llm_calls: 4,
        auto_apply: true,
        rerun_self_check: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("\u6392\u961f\u4e2d");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5f85\u6267\u884c");

    await advanceChapterInterventionTimers();
    await flushChapterInterventionPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1",
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("批量修订结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 完成");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("60 → 92");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).not.toContain("低分章节原文");

    await wrapper
      .get('[data-testid="self-check-revision-batch-rollback-1"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revisions/rev-batch-1/rollback",
      {
        confirm_rollback: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("已回滚");
  });
});
