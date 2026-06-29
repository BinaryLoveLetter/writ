import { describe, it, expect, beforeEach } from "vitest";
import {
  advanceChapterInterventionTimers,
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueLowScoreInterventionsWithLatestBatch,
  queueRevisionBatchResume,
  queueRevisionBatchStatus,
  resetChapterInterventionMocks,
  useChapterInterventionFakeTimers,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel revision batch resume scenarios", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("can restore a stale interrupted low-score revision batch after reload", async () => {
    useChapterInterventionFakeTimers();
    queueLowScoreInterventionsWithLatestBatch();

    const wrapper = await mountChapterInterventionPanel();

    queueRevisionBatchResume();
    queueRevisionBatchStatus();
    queueInterventions();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 待执行");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-resume"]').exists(),
    ).toBe(true);

    await wrapper
      .get('[data-testid="self-check-revision-batch-resume"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/resume",
      {
        confirm_resume: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 待执行");

    await advanceChapterInterventionTimers();
    await flushChapterInterventionPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 完成");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-resume"]').exists(),
    ).toBe(false);
  });
});
