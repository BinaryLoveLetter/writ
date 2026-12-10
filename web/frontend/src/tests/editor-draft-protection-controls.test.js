import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import EditorAiResultPanel from "../components/editor/EditorAiResultPanel.vue";
import EditorPageFrame from "../components/editor/EditorPageFrame.vue";
import EditorQualityPanel from "../components/editor/EditorQualityPanel.vue";
import QualityDetectionPanel from "../components/editor-quality/QualityDetectionPanel.vue";
import QualityReportOverview from "../components/editor-quality/QualityReportOverview.vue";
import SaveIndicator from "../components/SaveIndicator.vue";

describe("候选稿与正文保存状态说明", () => {
  it("真实页面嵌套的保存指示器明确显示未保存且无无效属性警告", () => {
    const warning = vi.spyOn(console, "warn").mockImplementation(() => {});
    const wrapper = mount(EditorPageFrame, {
      props: { saveIndicatorStatus: "unsaved" },
      global: { stubs: { SaveIndicator: false } },
    });

    try {
      const indicator = wrapper.getComponent(SaveIndicator);
      expect(indicator.get(".indicator-text").text()).toBe("未保存");
      expect(indicator.get(".save-indicator").classes()).toContain("unsaved");
      expect(warning).not.toHaveBeenCalled();
    } finally {
      wrapper.unmount();
      warning.mockRestore();
    }
  });

  it("候选明确尚未保存，替换操作明确会保存", () => {
    const wrapper = mount(EditorAiResultPanel, {
      props: { aiResult: "AI候选稿", selectedRefIds: [], availableRefs: [] },
    });

    expect(wrapper.get('[data-testid="ai-candidate-status"]').text()).toContain(
      "未保存",
    );
    expect(wrapper.get('[data-testid="replace-ai-result"]').text()).toContain(
      "替换并保存",
    );
  });

  it("过期候选说明原稿已变动，阻止追加和替换", () => {
    const wrapper = mount(EditorAiResultPanel, {
      props: {
        aiResult: "旧AI候选稿",
        aiResultStale: true,
        selectedRefIds: [],
        availableRefs: [],
      },
    });

    expect(wrapper.get('[data-testid="ai-candidate-status"]').text()).toContain(
      "已变化",
    );
    expect(
      wrapper.get('[data-testid="replace-ai-result"]').attributes(),
    ).toHaveProperty("disabled");
    expect(
      wrapper.get('[data-testid="append-ai-result"]').attributes(),
    ).toHaveProperty("disabled");
  });

  it("正文保存冲突持续呈现为可朗读错误，不只依靠短暂toast", () => {
    const wrapper = mount(EditorPageFrame, {
      props: {
        saveIndicatorStatus: "unsaved",
        saveError: "保存冲突：本地输入已保留，未覆盖服务器正文。",
      },
    });

    expect(wrapper.get('[role="alert"]').text()).toContain("本地输入已保留");
  });

  it("反检测完成明确只生成候选稿，不宣称正文已经改写", () => {
    const wrapper = mount(QualityDetectionPanel, {
      props: {
        aiDetectResult: { ai_probability: 0.8 },
        aiRewriteResult: { was_rewritten: true },
      },
    });

    expect(wrapper.text()).toContain("候选稿已生成，生成时未保存正文");
  });

  it("只有AI检测结果也能看到改写入口，无需先运行一致性检查", async () => {
    const wrapper = mount(EditorQualityPanel, {
      props: {
        writingChecklist: [],
        qualityReport: null,
        aiDetectResult: { ai_probability: 0.8, is_ai: true },
      },
    });

    expect(wrapper.text()).toContain("AI检测评分");
    await wrapper.get(".ai-rewrite-button").trigger("click");
    expect(wrapper.emitted("ai-rewrite-chapter")).toHaveLength(1);
    wrapper.unmount();
  });

  it("质量概览解释自然度满分100且越高越自然，不混同AI生成概率", () => {
    const wrapper = mount(QualityReportOverview, {
      props: {
        qualityReport: {
          ai_score: 80,
          coherence_score: 85,
          consistency_score: 90,
          overall_score: 85,
        },
      },
    });

    const firstScore = wrapper.get(".score-item");
    expect(firstScore.get(".score-label").text()).toBe("自然度");
    expect(firstScore.get(".score-value").text()).toBe("80/100");
    expect(wrapper.text()).toContain("越高越自然");
    wrapper.unmount();
  });

  it("辅助报告警告与已保存状态同时展示，不误导成正文未保存", () => {
    const wrapper = mount(EditorAiResultPanel, {
      props: {
        selectedRefIds: [],
        availableRefs: [],
        saveMessage: "已保存，旧稿快照已保留。",
        saveWarning: "辅助契约报告暂未更新，请稍后重试",
      },
    });

    expect(wrapper.text()).toContain("已保存，旧稿快照已保留");
    expect(wrapper.get('[data-testid="ai-save-warning"]').text()).toContain(
      "辅助契约报告",
    );
  });
});
