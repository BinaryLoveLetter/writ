import { describe, it, expect, beforeEach } from "vitest";
import {
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueLowScoreSelfCheckPlan,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel low-score revision", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("previews the first low-score chapter from the low-score action", async () => {
    queueLowScoreSelfCheckPlan({ includeOkChapter: true });

    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 2, "low_score");
    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(wrapper.get('[data-testid="self-check-queue"]').text()).toContain(
      "预计 2 次 LLM",
    );
    await wrapper.get('[data-testid="self-check-queue-item"]').trigger("click");
    expect(wrapper.emitted("open-chapter")).toEqual([[2]]);
  });
});
