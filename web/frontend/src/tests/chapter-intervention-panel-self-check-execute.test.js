import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueSelfCheckExecution,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel self-check queue execution", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("executes a confirmed missing self-check queue and renders metadata-only results", async () => {
    queueInterventions();
    queueSelfCheckQueue("run_missing_self_checks", 1, "missing");
    queueSelfCheckExecution(1);
    queueInterventions();

    const wrapper = await mountChapterInterventionPanel();

    await wrapper
      .get('[data-testid="self-check-action-run_missing_self_checks"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    await wrapper
      .get('[data-testid="self-check-queue-execute"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/execute",
      {
        action_type: "run_missing_self_checks",
        limit: 1,
        confirm_llm: true,
        max_llm_calls: 1,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).toContain("1 完成");
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).toContain("PASS");
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).not.toContain("RAW_SELF_CHECK_TEXT");
  });
});
