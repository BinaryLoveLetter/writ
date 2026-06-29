import { describe, it, expect, beforeEach } from "vitest";
import {
  advanceChapterInterventionTimers,
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueLowScoreInterventions,
  queueRevisionBatchRetryStart,
  queueRevisionBatchStart,
  queueRevisionBatchStatus,
  queueRevisionBatchStatusWithFailure,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
  useChapterInterventionFakeTimers,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel revision batch retry", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("can retry failed low-score revision batch items", async () => {
    useChapterInterventionFakeTimers();
    queueLowScoreInterventions();

    const wrapper = await mountChapterInterventionPanel();

    queueSelfCheckQueue("revise_low_score_chapters", 0, "low_score");
    queueRevisionBatchStart();
    queueRevisionBatchStatusWithFailure();
    queueInterventions();
    queueRevisionBatchRetryStart();
    queueRevisionBatchStatus();
    queueInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushChapterInterventionPromises();
    await advanceChapterInterventionTimers();
    await flushChapterInterventionPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 \u5931\u8d25");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-retry"]').exists(),
    ).toBe(true);

    await wrapper
      .get('[data-testid="self-check-revision-batch-retry"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/retry-failed",
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 \u5f85\u6267\u884c");

    await advanceChapterInterventionTimers();
    await flushChapterInterventionPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5b8c\u6210");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-retry"]').exists(),
    ).toBe(false);
  });
});
