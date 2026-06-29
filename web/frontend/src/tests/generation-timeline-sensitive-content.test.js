import { describe, it, expect, beforeEach } from "vitest";
import { DEFAULT_TIMELINE_PHASES } from "./generation-timeline-payloads";
import {
  mountGenerationTimeline,
  queuePhaseOverview,
  resetGenerationTimelineMocks,
} from "./generation-timeline-test-utils";

describe("GenerationTimeline sensitive content guard", () => {
  beforeEach(() => {
    resetGenerationTimelineMocks();
  });

  it("不暴露敏感内容", async () => {
    queuePhaseOverview(
      DEFAULT_TIMELINE_PHASES.map((phase) =>
        phase.phase === "generate" ? { ...phase, status: "failed" } : phase,
      ),
    );

    const wrapper = await mountGenerationTimeline();

    const text = wrapper.text();
    expect(text).not.toContain("content");
    expect(text).not.toContain("prompt");
    expect(text).not.toContain("api_key");
    expect(/sk-[a-z]/.test(text)).toBe(false);
    expect(text).not.toContain("payload");
  });
});
