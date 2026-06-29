import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushPublishReadinessPromises,
  mountPublishReadinessPanel,
  queuePublishReadiness,
  queuePublishReadinessThresholds,
  resetPublishReadinessMocks,
} from "./publish-readiness-panel-test-utils";

describe("PublishReadinessPanel threshold guide", () => {
  beforeEach(() => {
    resetPublishReadinessMocks();
  });

  it("loads threshold guide on demand", async () => {
    queuePublishReadiness();
    queuePublishReadinessThresholds();

    const wrapper = await mountPublishReadinessPanel();

    await wrapper
      .get('[data-testid="readiness-threshold-toggle"]')
      .trigger("click");
    await flushPublishReadinessPromises();

    expect(axios.get).toHaveBeenNthCalledWith(
      3,
      "/novels/publish-readiness/thresholds",
    );
    expect(
      wrapper.get('[data-testid="readiness-thresholds"]').text(),
    ).toContain("不调用 LLM");
    expect(wrapper.text()).toContain("min_progress_pct");
    expect(wrapper.text()).toContain("chapters.none");
  });
});
