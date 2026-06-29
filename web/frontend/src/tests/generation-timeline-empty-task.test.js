import { describe, it, expect, beforeEach } from "vitest";
import {
  mountGenerationTimeline,
  resetGenerationTimelineMocks,
} from "./generation-timeline-test-utils";

describe("GenerationTimeline empty task state", () => {
  beforeEach(() => {
    resetGenerationTimelineMocks();
  });

  it("无 taskId 时显示占位", async () => {
    const wrapper = await mountGenerationTimeline({ taskId: "" });

    expect(wrapper.text()).toContain("暂无生成数据");
  });
});
