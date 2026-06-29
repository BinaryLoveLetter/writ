import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountLlmControlAfterLoad,
  resetLlmControlMocks,
} from "./llm-control-panel-test-utils";

describe("LlmControlPanel", () => {
  beforeEach(() => {
    resetLlmControlMocks();
  });

  it("loads and renders safe LLM routing and budget data", async () => {
    const wrapper = await mountLlmControlAfterLoad();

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
