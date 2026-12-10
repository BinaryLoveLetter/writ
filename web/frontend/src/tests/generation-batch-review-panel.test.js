import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import GenerationBatchReviewPanel from "../components/full-novel-generator/GenerationBatchReviewPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("GenerationBatchReviewPanel", () => {
  it("loads and shows batch review after generation completes", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          range: { start_chapter: 1, end_chapter: 3 },
          task: { completed_count: 3, failed_count: 0 },
          self_check: {
            status: "ready",
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 0,
          },
          story_scale_quality: {
            status: "ready",
            warning_count: 0,
            chapters_with_warnings: 0,
          },
          publish_compliance: {
            status: "ready",
            score: 96,
            blocker_count: 0,
            warning_count: 0,
          },
          recommendation: {
            expand_allowed: true,
            message: "本批次复盘通过，可考虑扩大到下一稳定批次。",
          },
          pipeline: {
            stage: "trial",
            stage_label: "首轮试跑",
            next_action: {
              action: "continue_expand",
              label: "继续扩大",
              message: "批次复盘通过，可启动下一批。",
              start_next_batch_allowed: true,
            },
            phase_gate: {
              manual_review_every_chapters: 0,
            },
          },
          next_run: {
            available: true,
            label: "复盘扩大下一批",
            start_chapter: 4,
            end_chapter: 10,
            chapter_count: 7,
            total_chapters: 10,
            requires_readiness_gate: true,
          },
        },
      },
    });
    window.confirm = vi.fn(() => true);
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          range: { start_chapter: 1, end_chapter: 50 },
          task: { completed_count: 50, failed_count: 0 },
          self_check: {
            status: "ready",
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 0,
          },
          story_scale_quality: {
            status: "ready",
            warning_count: 0,
            chapters_with_warnings: 0,
          },
          publish_compliance: {
            status: "ready",
            score: 100,
            blocker_count: 0,
            warning_count: 0,
          },
          recommendation: {
            expand_allowed: true,
            message: "阶段复核已完成，可继续扩大下一批。",
          },
          pipeline: {
            stage: "phase_gate",
            stage_label: "阶段闸门",
            next_action: {
              action: "continue_expand",
              label: "继续扩大",
              message: "阶段复核已完成，可启动下一批。",
              start_next_batch_allowed: true,
            },
            phase_gate: {
              manual_review_every_chapters: 50,
              completed: true,
              requires_manual_review: false,
            },
          },
          phase_review_checklist: {
            available: true,
            required: true,
            status: "completed",
            items: [],
          },
          next_run: {
            available: true,
            label: "复盘扩大下一批",
            start_chapter: 51,
            end_chapter: 80,
            chapter_count: 30,
            total_chapters: 80,
            requires_readiness_gate: true,
          },
        },
      },
    });

    const wrapper = mount(GenerationBatchReviewPanel, {
      props: {
        taskId: "task-1",
        isGenerating: false,
        completedChapters: 3,
        failedChapters: 0,
      },
    });
    await Promise.resolve();
    await Promise.resolve();

    expect(axios.get).toHaveBeenCalledWith("/generator/batch-review/task-1", {
      silent: true,
    });
    expect(wrapper.text()).toContain("批次复盘");
    expect(wrapper.text()).toContain("扩大批次建议");
    expect(wrapper.text()).toContain("当前阶段：首轮试跑");
    expect(wrapper.text()).toContain("下一步：继续扩大");
    expect(wrapper.text()).toContain("第1-3章");
    expect(wrapper.text()).toContain("下一批：第4-10章");
    expect(wrapper.text()).toContain("覆盖 100%");
    expect(wrapper.text()).toContain("分数 96/100");

    await wrapper.find(".start-next-button").trigger("click");

    expect(window.confirm).toHaveBeenCalledWith(
      expect.stringContaining("第4-10章"),
    );
    expect(wrapper.emitted("start-next-batch")?.[0]?.[0]).toEqual(
      expect.objectContaining({
        start_chapter: 4,
        total_chapters: 10,
        requires_readiness_gate: true,
      }),
    );
  });

  it("shows phase gate and disables next batch start", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          range: { start_chapter: 1, end_chapter: 50 },
          task: { completed_count: 50, failed_count: 0 },
          self_check: {
            status: "ready",
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 0,
          },
          story_scale_quality: {
            status: "ready",
            warning_count: 0,
            chapters_with_warnings: 0,
          },
          publish_compliance: {
            status: "ready",
            score: 100,
            blocker_count: 0,
            warning_count: 0,
          },
          recommendation: {
            expand_allowed: false,
            message: "已到达阶段闸门，先完成人工阶段复核，再扩大下一批。",
          },
          pipeline: {
            stage: "phase_gate",
            stage_label: "阶段闸门",
            next_action: {
              action: "phase_review",
              label: "阶段复核",
              message:
                "已到达阶段闸门，先复核人物状态、伏笔债务、主线漂移和失败恢复记录。",
              start_next_batch_allowed: false,
            },
            phase_gate: {
              manual_review_every_chapters: 50,
              requires_manual_review: true,
            },
          },
          phase_review_checklist: {
            available: true,
            required: true,
            status: "action_required",
            title: "阶段复核清单",
            summary: "完成五类阶段复核后，才允许继续扩大下一批。",
            items: [
              {
                id: "character_state",
                label: "人物状态",
                description: "核对核心人物状态。",
                required: true,
              },
              {
                id: "foreshadowing_debt",
                label: "伏笔债务",
                description: "核对伏笔债务。",
                required: true,
              },
              {
                id: "mainline_drift",
                label: "主线漂移",
                description: "核对主线漂移。",
                required: true,
              },
              {
                id: "failure_recovery",
                label: "失败恢复",
                description: "核对失败恢复。",
                required: true,
              },
              {
                id: "publish_compliance",
                label: "发布合规",
                description: "核对发布合规。",
                required: true,
              },
            ],
            next_run_after_completion: {
              available: true,
              label: "复盘扩大下一批",
              start_chapter: 51,
              end_chapter: 80,
              chapter_count: 30,
              total_chapters: 80,
              requires_readiness_gate: true,
            },
          },
          next_run: {
            available: false,
            blocked_reason: "recommendation_blocked",
          },
        },
      },
    });
    window.confirm = vi.fn(() => true);

    const wrapper = mount(GenerationBatchReviewPanel, {
      props: {
        taskId: "task-phase",
        isGenerating: false,
        completedChapters: 50,
        failedChapters: 0,
      },
    });
    await Promise.resolve();
    await Promise.resolve();

    expect(wrapper.text()).toContain("当前阶段：阶段闸门");
    expect(wrapper.text()).toContain("下一步：阶段复核");
    expect(wrapper.text()).toContain("阶段复核间隔：每 50 章");
    expect(
      wrapper.find(".start-next-button").attributes("disabled"),
    ).toBeDefined();

    await wrapper.find(".start-next-button").trigger("click");

    expect(wrapper.emitted("start-next-batch")).toBeUndefined();

    await wrapper.find(".phase-checklist-toggle").trigger("click");

    expect(wrapper.text()).toContain("阶段复核清单");
    expect(wrapper.text()).toContain("人物状态");
    expect(wrapper.text()).toContain("伏笔债务");
    expect(wrapper.text()).toContain("主线漂移");
    expect(wrapper.text()).toContain("失败恢复");
    expect(wrapper.text()).toContain("发布合规");
    expect(
      wrapper.find(".phase-checklist-start").attributes("disabled"),
    ).toBeDefined();

    const checkboxes = wrapper.findAll(".phase-checklist-item input");
    expect(checkboxes).toHaveLength(5);
    for (const checkbox of checkboxes) {
      await checkbox.setValue(true);
    }

    expect(
      wrapper.find(".phase-checklist-start").attributes("disabled"),
    ).toBeUndefined();
    await wrapper.find(".phase-checklist-start").trigger("click");

    expect(window.confirm).toHaveBeenCalledWith(
      expect.stringContaining("第51-80章"),
    );
    expect(axios.post).toHaveBeenCalledWith(
      "/generator/batch-review/task-phase/phase-review-complete",
      {
        completed_item_ids: [
          "character_state",
          "foreshadowing_debt",
          "mainline_drift",
          "failure_recovery",
          "publish_compliance",
        ],
      },
      { silent: true },
    );
    expect(wrapper.emitted("start-next-batch")?.[0]?.[0]).toEqual(
      expect.objectContaining({
        start_chapter: 51,
        total_chapters: 80,
        phase_review_completed: true,
      }),
    );
  });
});
