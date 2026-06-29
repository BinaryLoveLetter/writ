import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountChapterInterventionAfterLoad,
  mountChapterInterventionPanel,
  queueEmptyInterventionsWithMissingSelfCheckPlan,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel basic and self-check queue", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("loads and renders chapter intervention summaries", async () => {
    const wrapper = await mountChapterInterventionAfterLoad();

    expect(axios.get).toHaveBeenCalledWith("/chapters/interventions/novel-1");
    expect(axios.get).toHaveBeenCalledWith("/chapters/self-check-plan/novel-1");
    expect(wrapper.text()).toContain("章节人工干预");
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "50% 覆盖",
    );
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "补齐缺失自检 1",
    );
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "需 LLM",
    );
    expect(wrapper.text()).toContain("#1 第一章");
    expect(wrapper.text()).toContain("chapter.low_word_count");
    expect(wrapper.text()).toContain("扩写本章");
    expect(wrapper.text()).toContain("自检 good");
  });

  it("renders the self-check plan when intervention chapters are empty", async () => {
    queueEmptyInterventionsWithMissingSelfCheckPlan();

    const wrapper = await mountChapterInterventionPanel();

    expect(wrapper.find(".intervention-empty").exists()).toBe(false);
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "补齐缺失自检 1",
    );
    expect(wrapper.find(".intervention-list").exists()).toBe(false);
  });
});
