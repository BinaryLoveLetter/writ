import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueLowScoreInterventions,
  queueRevisionBatchCancel,
  queueRevisionBatchStart,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
  useChapterInterventionFakeTimers,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel revision batch recovery scenarios", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("can cancel a pending low-score revision batch", async () => {
    useChapterInterventionFakeTimers();
    queueLowScoreInterventions();

    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 0, "low_score");
    queueRevisionBatchStart();
    queueRevisionBatchCancel();
    queueInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-cancel"]').exists(),
    ).toBe(true);
    await wrapper
      .get('[data-testid="self-check-revision-batch-cancel"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/cancel",
      {
        confirm_cancel: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("\u5df2\u53d6\u6d88");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5df2\u8df3\u8fc7");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-cancel"]').exists(),
    ).toBe(false);
  });
});
