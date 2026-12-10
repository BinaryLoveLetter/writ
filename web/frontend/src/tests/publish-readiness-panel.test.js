import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountPublishReadinessAfterLoad,
  resetPublishReadinessMocks,
} from "./publish-readiness-panel-test-utils";

describe("PublishReadinessPanel", () => {
  beforeEach(() => {
    resetPublishReadinessMocks();
  });

  it("loads and renders readiness summary and issues", async () => {
    const wrapper = await mountPublishReadinessAfterLoad();

    expect(axios.get).toHaveBeenCalledWith("/novels/novel-1/publish-readiness");
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/publish-manual-review-plan",
    );
    expect(wrapper.get('[data-testid="readiness-status"]').text()).toContain(
      "42",
    );
    expect(wrapper.text()).toContain("未通过");
    expect(wrapper.text()).toContain("progress.incomplete");
    expect(wrapper.text()).toContain("chapter.low_word_count");
    expect(wrapper.text()).toContain("#2");
    expect(wrapper.get('[data-testid="manual-review-plan"]').text()).toContain(
      "人工抽样复核",
    );
    expect(wrapper.get('[data-testid="manual-review-plan"]').text()).toContain(
      "章节偏短",
    );
  });
});
