import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import LlmControlPanel from "../components/LlmControlPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

describe("LlmControlPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads and renders safe LLM routing and budget data", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          secret_values_exposed: false,
          routing: {
            writing_model: "openai/MiniMax-M2.7",
            monitoring_model: "openai/MiniMax-M2.7",
            is_dual_model: false,
            api_key_configured: true,
            base_url_configured: true,
          },
          usage: {
            writing_calls: 2,
            monitoring_calls: 4,
            total_calls: 6,
          },
          budget: {
            remaining_chapters: 8,
            estimated_remaining_words: 24000,
            estimated_total_tokens: 62000,
            estimated_total_calls: 24,
            recommended_drill_profile: "medium",
          },
          drill: {
            recommended_profile: "medium",
            guards: {
              max_chapters_without_allow_large: 30,
            },
          },
          warnings: ["Run a short live drill before full generation."],
        },
      },
    });

    const wrapper = mount(LlmControlPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/llm-control-report",
    );
    expect(wrapper.text()).toContain("openai/MiniMax-M2.7");
    expect(wrapper.text()).toContain("调用计数");
    expect(wrapper.text()).toContain("6");
    expect(wrapper.text()).toContain("8 章");
    expect(wrapper.text()).toContain("2.4 万字");
    expect(wrapper.text()).toContain("压测档位");
    expect(wrapper.text()).toContain("medium");
    expect(wrapper.text()).toContain("24 次调用");
    expect(wrapper.text()).toContain("本报告不调用 LLM");
    expect(
      wrapper.get('[data-testid="llm-control-warnings"]').text(),
    ).toContain("short live drill");
  });
});
