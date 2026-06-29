import { describe, it, expect, beforeEach } from "vitest";
import { DEFAULT_TIMELINE_PHASES } from "./generation-timeline-payloads";
import {
  mountGenerationTimeline,
  queuePhaseOverview,
  resetGenerationTimelineMocks,
} from "./generation-timeline-test-utils";

describe("GenerationTimeline states", () => {
  beforeEach(() => {
    resetGenerationTimelineMocks();
  });

  it("显示失败阶段和失败原因", async () => {
    queuePhaseOverview(
      DEFAULT_TIMELINE_PHASES.map((phase) =>
        phase.phase === "generate" ? { ...phase, status: "failed" } : phase,
      ),
      {
        error_summary: "AI生成失败: 连接超时",
      },
    );

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("失败");
    expect(wrapper.text()).toContain("连接超时");
  });

  it("显示重试次数", async () => {
    queuePhaseOverview(DEFAULT_TIMELINE_PHASES, {
      retry_count: 2,
    });

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("已重试 2 次");
  });
});
