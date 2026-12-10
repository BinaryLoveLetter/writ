import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import GenerationNextActionCenter from "../components/full-novel-generator/GenerationNextActionCenter.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("GenerationNextActionCenter", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.confirm = vi.fn(() => true);
  });

  it("shows and emits the next batch action when backend releases it", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          task: { failed_count: 0 },
          recommendation: {
            action: "expand_next_batch",
            expand_allowed: true,
            message: "阶段复核已完成，可继续扩大下一批。",
          },
          pipeline: {
            next_action: {
              action: "continue_expand",
              message: "阶段复核已完成，可启动下一批。",
              start_next_batch_allowed: true,
            },
          },
          next_run: {
            available: true,
            start_chapter: 51,
            end_chapter: 80,
            total_chapters: 80,
            requires_readiness_gate: true,
          },
        },
      },
    });

    const wrapper = mount(GenerationNextActionCenter, {
      props: {
        taskId: "task-ready",
        isGenerating: false,
        completedChapters: 50,
        failedChapters: 0,
      },
    });
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/batch-review/task-ready",
      {
        silent: true,
      },
    );
    expect(wrapper.text()).toContain("下一批可启动");
    expect(wrapper.text()).toContain("第51-80章");

    await wrapper.find(".primary-action").trigger("click");

    expect(window.confirm).toHaveBeenCalledWith(
      expect.stringContaining("第51-80章"),
    );
    expect(wrapper.emitted("start-next-batch")?.[0]?.[0]).toEqual(
      expect.objectContaining({
        start_chapter: 51,
        total_chapters: 80,
      }),
    );
  });

  it("shows phase gate action without starting a batch before checklist completion", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          task: { failed_count: 0 },
          recommendation: {
            action: "phase_gate_review",
            expand_allowed: false,
            message: "已到达阶段闸门，先完成人工阶段复核。",
          },
          pipeline: {
            next_action: {
              action: "phase_review",
              message:
                "已到达阶段闸门，先复核人物状态、伏笔债务、主线漂移和失败恢复记录。",
              start_next_batch_allowed: false,
            },
          },
          phase_review_checklist: {
            status: "action_required",
            required: true,
          },
          next_run: {
            available: false,
          },
        },
      },
    });

    const wrapper = mount(GenerationNextActionCenter, {
      props: {
        taskId: "task-phase",
        isGenerating: false,
        completedChapters: 50,
        failedChapters: 0,
      },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("阶段闸门待处理");
    expect(wrapper.text()).toContain("一键生成阶段复核清单");
    expect(wrapper.find(".primary-action").exists()).toBe(false);
    expect(wrapper.emitted("start-next-batch")).toBeUndefined();
  });
});
