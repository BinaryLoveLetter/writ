import { describe, it, expect, beforeEach } from "vitest";
import { DEFAULT_TIMELINE_PHASES } from "./generation-timeline-payloads";
import {
  axios,
  mountGenerationTimeline,
  queuePhaseOverview,
  resetGenerationTimelineMocks,
} from "./generation-timeline-test-utils";

describe("GenerationTimeline", () => {
  beforeEach(() => {
    resetGenerationTimelineMocks();
  });

  it("显示六阶段时间线", async () => {
    queuePhaseOverview([
      DEFAULT_TIMELINE_PHASES[0],
      { ...DEFAULT_TIMELINE_PHASES[1], status: "active" },
      { ...DEFAULT_TIMELINE_PHASES[2], status: "pending" },
      { ...DEFAULT_TIMELINE_PHASES[3], status: "pending" },
      { ...DEFAULT_TIMELINE_PHASES[4], status: "pending" },
      { ...DEFAULT_TIMELINE_PHASES[5], status: "pending" },
    ]);

    const wrapper = await mountGenerationTimeline();
    expect(axios.get).toHaveBeenCalledWith(
      "/generator/tasks/test-task-1/phase-overview",
    );

    expect(wrapper.text()).toContain("准备上下文");
    expect(wrapper.text()).toContain("AI 生成");
    expect(wrapper.text()).toContain("规则审查");
    expect(wrapper.text()).toContain("质量检查");
    expect(wrapper.text()).toContain("后处理");
    expect(wrapper.text()).toContain("保存完成");
  });

  it("显示已完成阶段的标记", async () => {
    queuePhaseOverview([
      { phase: "prepare_context", label: "准备上下文", status: "completed" },
      { phase: "generate", label: "AI 生成", status: "completed" },
      { phase: "rule_audit", label: "规则审查", status: "active" },
      { phase: "quality_check", label: "质量检查", status: "pending" },
      { phase: "postprocess", label: "后处理", status: "pending" },
      { phase: "save", label: "保存完成", status: "pending" },
    ]);

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("已完成");
    expect(wrapper.text()).toContain("进行中");
    expect(wrapper.text()).toContain("等待中");
  });

  it("质量检查阶段显示评分", async () => {
    queuePhaseOverview(
      DEFAULT_TIMELINE_PHASES.map((phase) =>
        phase.phase === "quality_check"
          ? { ...phase, overall_score: 85 }
          : phase,
      ),
    );

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("85");
  });

  it("显示篇幅分型审稿摘要", async () => {
    queuePhaseOverview(DEFAULT_TIMELINE_PHASES, {
      story_scale_quality_events: [
        {
          chapter_number: 11,
          mode: "short_form",
          label: "短篇/短故事",
          warning_count: 1,
          issues: [
            {
              type: "story_scale_short_closure_risk",
              description: "短篇后段仍在制造新悬念。",
            },
          ],
        },
      ],
    });

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("篇幅分型审稿摘要");
    expect(wrapper.text()).toContain("第11章");
    expect(wrapper.text()).toContain("短篇/短故事");
    expect(wrapper.text()).toContain("短篇后段仍在制造新悬念。");
  });

  it("显示阶段体检建议", async () => {
    queuePhaseOverview(DEFAULT_TIMELINE_PHASES, {
      story_scale_health_check: {
        mode: "medium_form",
        label: "中篇",
        current_chapter: 40,
        total_chapters: 120,
        cadence_label: "每 10 章阶段体检，三幕边界强制体检",
        due_now: true,
        next_check_chapter: 50,
        risk_level: "medium",
        check_type: "周期体检",
        checklist: ["检查当前幕目标是否推进"],
      },
    });

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("阶段体检建议");
    expect(wrapper.text()).toContain("现在建议体检");
    expect(wrapper.text()).toContain("中篇");
    expect(wrapper.text()).toContain("第 40 / 120 章");
    expect(wrapper.text()).toContain("检查当前幕目标是否推进");
  });

  it("显示待完成的阶段闸门", async () => {
    queuePhaseOverview(DEFAULT_TIMELINE_PHASES, {
      phase_review_gate: {
        status: "pending",
        label: "待阶段复核",
        message: "已到达阶段闸门，需完成五类复核。",
        start_chapter: 1,
        end_chapter: 50,
        completed_count: 0,
        required_count: 5,
        released: false,
      },
    });

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("阶段闸门");
    expect(wrapper.text()).toContain("待阶段复核");
    expect(wrapper.text()).toContain("第 1-50 章");
    expect(wrapper.text()).toContain("复核项 0 / 5");
  });

  it("显示已放行的阶段闸门", async () => {
    queuePhaseOverview(DEFAULT_TIMELINE_PHASES, {
      phase_review_gate: {
        status: "released",
        label: "阶段复核已完成，已放行下一批",
        message: "阶段闸门已通过，后端已允许继续扩大下一批。",
        start_chapter: 1,
        end_chapter: 50,
        completed_count: 5,
        required_count: 5,
        released: true,
      },
    });

    const wrapper = await mountGenerationTimeline();

    expect(wrapper.text()).toContain("阶段复核已完成，已放行下一批");
    expect(wrapper.text()).toContain("复核项 5 / 5");
  });
});
