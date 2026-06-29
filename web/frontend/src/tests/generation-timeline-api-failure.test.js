import { describe, it, expect, beforeEach } from "vitest";
import {
  mountGenerationTimeline,
  queuePhaseOverviewFailure,
  resetGenerationTimelineMocks,
} from "./generation-timeline-test-utils";

describe("GenerationTimeline API failure state", () => {
  beforeEach(() => {
    resetGenerationTimelineMocks();
  });

  it("API 失败时静默处理", async () => {
    queuePhaseOverviewFailure();

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("暂无生成数据");
  });
});
