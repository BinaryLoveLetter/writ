import { describe, it, expect, beforeEach } from "vitest";
import {
  mountTaskCenterAfterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter revision batch card", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("renders low-score revision batch snapshots and retry action", async () => {
    const wrapper = await mountTaskCenterAfterInitialLoad();

    expect(wrapper.text()).toContain("修订批次");
    expect(wrapper.text()).toContain("任务 rev-batch-1");
    expect(wrapper.text()).toContain("条目 1/2");
    expect(wrapper.text()).toContain("LLM 2/4");
    expect(wrapper.text()).toContain("重试失败项");
  });
});
