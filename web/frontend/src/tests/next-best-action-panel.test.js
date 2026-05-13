import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import NextBestActionPanel from "../components/NextBestActionPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

describe("NextBestActionPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  function mockActions() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          actions: [
            {
              type: "publish_blockers",
              priority: "high",
              label: "修复发布阻断项",
              description: "发布检查仍有 1 个阻断项。",
              llm_calls: false,
            },
            {
              type: "continue_generation",
              priority: "medium",
              label: "继续生成章节",
              description: "还剩 2 章。",
              llm_calls: true,
            },
            {
              type: "chapter_intervention",
              priority: "medium",
              label: "扩写短章节",
              description: "第 1 章低于目标字数。",
              chapter_number: 1,
              llm_calls: false,
            },
          ],
        },
      },
    });
  }

  it("loads and renders next best actions", async () => {
    mockActions();

    const wrapper = mount(NextBestActionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith("/novels/novel-1/next-actions");
    expect(wrapper.text()).toContain("下一步创作动作");
    expect(wrapper.text()).toContain("修复发布阻断项");
    expect(wrapper.text()).toContain("继续生成章节");
    expect(wrapper.text()).toContain("会调用 LLM");
  });

  it("routes action clicks to focused events", async () => {
    mockActions();

    const wrapper = mount(NextBestActionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    const rows = wrapper.findAll(".action-row");
    await rows[0].trigger("click");
    await rows[1].trigger("click");
    await rows[2].trigger("click");

    expect(wrapper.emitted("open-readiness")).toBeTruthy();
    expect(wrapper.emitted("open-generator")).toBeTruthy();
    expect(wrapper.emitted("open-chapter")).toEqual([[1]]);
  });
});
