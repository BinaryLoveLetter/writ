import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueLowScoreSelfCheckPlan,
  queueRevisionApply,
  queueRevisionDraft,
  queueRevisionRollback,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel low-score revision apply", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("applies a revision draft, reruns self-check, and rolls back by revision id", async () => {
    queueLowScoreSelfCheckPlan();

    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 2, "low_score");
    queueRevisionDraft(2);
    queueRevisionApply(2);
    queueInterventions();
    queueRevisionRollback(2);
    queueInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await wrapper
      .get('[data-testid="self-check-revision-draft"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await wrapper
      .get('[data-testid="self-check-revision-apply"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-apply",
      {
        chapter_number: 2,
        draft_content: "这是只供人工确认的修订草稿。",
        confirm_apply: true,
        rerun_self_check: true,
        confirm_llm: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("修订结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("复检通过");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("PASS");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).not.toContain("低分章节原文");

    await wrapper
      .get('[data-testid="self-check-revision-rollback"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revisions/rev-1/rollback",
      {
        confirm_rollback: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-rollback-result"]').text(),
    ).toContain("回滚结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-rollback-result"]').text(),
    ).toContain("已回滚");
  });
});
