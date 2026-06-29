import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueLowScoreSelfCheckPlan,
  queueRevisionDraft,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel low-score revision draft and apply", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("creates a draft-only revision for a low-score queue item", async () => {
    queueLowScoreSelfCheckPlan();

    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 2, "low_score");
    queueRevisionDraft(2);
    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    await wrapper
      .get('[data-testid="self-check-revision-draft"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-draft",
      {
        chapter_number: 2,
        confirm_llm: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("修订草稿");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("未保存");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("这是只供人工确认的修订草稿");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).not.toContain("低分章节原文");
  });
});
