import { describe, expect, it } from "vitest";
import {
  phaseOverviewData,
  phaseOverviewStateFromResponse,
} from "../utils/generationTimelineView";

describe("generationTimelineView", () => {
  it("normalizes wrapped, flat and empty phase overview responses", () => {
    const overview = {
      phases: [{ phase: "generate", status: "active" }],
      error_summary: "生成失败",
      retry_count: 2,
      story_scale_quality_events: [{ chapter_number: 11, warning_count: 1 }],
      story_scale_health_check: { mode: "medium_form", due_now: true },
      phase_review_gate: { status: "pending", label: "待阶段复核" },
    };
    const fallback = { phases: [] };

    expect(phaseOverviewData({ data: overview })).toBe(overview);
    expect(phaseOverviewData(null, fallback)).toBe(fallback);
    expect(phaseOverviewStateFromResponse({ data: overview })).toEqual({
      phases: [{ phase: "generate", status: "active" }],
      errorSummary: "生成失败",
      retryCount: 2,
      storyScaleQualityEvents: [{ chapter_number: 11, warning_count: 1 }],
      storyScaleHealthCheck: { mode: "medium_form", due_now: true },
      phaseReviewGate: { status: "pending", label: "待阶段复核" },
    });
    expect(phaseOverviewStateFromResponse(overview)).toEqual({
      phases: [{ phase: "generate", status: "active" }],
      errorSummary: "生成失败",
      retryCount: 2,
      storyScaleQualityEvents: [{ chapter_number: 11, warning_count: 1 }],
      storyScaleHealthCheck: { mode: "medium_form", due_now: true },
      phaseReviewGate: { status: "pending", label: "待阶段复核" },
    });
    expect(phaseOverviewStateFromResponse(null)).toEqual({
      phases: [],
      errorSummary: "",
      retryCount: 0,
      storyScaleQualityEvents: [],
      storyScaleHealthCheck: null,
      phaseReviewGate: null,
    });
  });
});
