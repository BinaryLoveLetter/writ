import { describe, expect, it } from "vitest";
import { mountConfig } from "./generator-config-mount";

describe("GeneratorConfig", () => {
  it("relays scale and volume edits", async () => {
    const wrapper = mountConfig();

    await wrapper.findAll(".scale-card")[1].trigger("click");
    await wrapper.find(".vol-title-input").setValue("名震天下");

    expect(wrapper.emitted("select-scale")).toEqual([["long"]]);
    expect(wrapper.emitted("update-volume")).toEqual([
      [{ index: 0, field: "title", value: "名震天下" }],
    ]);
  });

  it("emits full config updates from numeric and mode controls", async () => {
    const wrapper = mountConfig();

    await wrapper.findAll('input[type="number"]')[0].setValue("80");
    await wrapper.findAll('input[type="radio"]')[1].setChecked();

    const updates = wrapper.emitted("update:config");
    expect(updates[0][0]).toMatchObject({
      total_chapters: 80,
      chapter_length: 3000,
      sequential_generation: true,
    });
    expect(updates[1][0]).toMatchObject({
      total_chapters: 67,
      sequential_generation: false,
    });
  });

  it("shows provider preflight status and emits preflight action", async () => {
    const wrapper = mountConfig({
      providerPreflight: {
        success: false,
        category: "quota_exceeded",
        operator_message: "额度不足或套餐用量触顶。",
        model: "test-model",
        client_type: "LLMClient",
        latency_ms: 123,
        retryable: false,
      },
    });

    expect(wrapper.text()).toContain("预检失败");
    expect(wrapper.text()).toContain("quota_exceeded");

    await wrapper.find(".btn-preflight").trigger("click");

    expect(wrapper.emitted("run-generation-readiness")).toEqual([[]]);
  });

  it("shows combined generation readiness summary", () => {
    const wrapper = mountConfig({
      generationReadiness: {
        summary: {
          local_status: "action_required",
          sections: {
            provider_preflight: "not_run",
            self_check: "action_required",
            story_scale_health: "due",
            publish_compliance: "review",
          },
        },
        self_check: {
          status: "action_required",
          message: "存在缺失、异常或低分章节自检。",
          coverage_pct: 75,
          missing_count: 1,
          invalid_count: 0,
          low_score_count: 1,
        },
        story_scale_health: {
          status: "due",
          message: "当前建议执行阶段体检。",
          label: "短篇/短故事",
          check_type: "终局/收束体检",
        },
        publish_compliance: {
          status: "review",
          message: "当前已写章节存在发布前建议复核项。",
          score: 82,
          blocker_count: 0,
          warning_count: 2,
          qidian_issue_count: 1,
          top_issues: [
            {
              code: "chapter.audit.qidian_real_person_or_event",
              severity: "warning",
              message: "起点发布复核：真实人物、真实事件或现实案件风险",
              chapter_number: 2,
            },
          ],
        },
        run_strategy: {
          label: "千万字长篇",
          first_run_chapters: 10,
          batch_chapters: 30,
          checkpoint_interval_chapters: 5,
          remaining_chapters: 5000,
          estimated_batches: 167,
          max_failed_chapters_before_stop: 2,
          max_consecutive_failures: 1,
          steps: [
            {
              name: "trial",
              label: "首轮试跑",
              chapters: 10,
              goal: "验证题材口吻、开篇承诺、章节节奏和自检链路。",
            },
          ],
          executable_runs: [
            {
              type: "smoke",
              label: "按策略烟测",
              start_chapter: 1,
              end_chapter: 3,
              total_chapters: 3,
              checkpoint_interval: 1,
            },
            {
              type: "trial",
              label: "按策略首轮试跑",
              start_chapter: 1,
              end_chapter: 10,
              total_chapters: 10,
              checkpoint_interval: 5,
            },
          ],
        },
        actions: [
          {
            type: "run_story_scale_health_review",
            label: "执行终局/收束体检",
            requires_llm: false,
          },
        ],
      },
    });

    expect(wrapper.text()).toContain("生成前一键预检");
    expect(wrapper.text()).toContain("自检覆盖");
    expect(wrapper.text()).toContain("终局/收束体检");
    expect(wrapper.text()).toContain("起点发布合规");
    expect(wrapper.text()).toContain("分段开跑策略");
    expect(wrapper.text()).toContain("首轮试跑 10 章");
    expect(wrapper.text()).toContain("稳定批次 30 章");
    expect(wrapper.text()).toContain("按策略烟测：第1-3章");
    expect(wrapper.text()).toContain("真实人物、真实事件或现实案件风险");
  });

  it("emits segmented start config from readiness strategy", async () => {
    const smokeRun = {
      type: "smoke",
      label: "按策略烟测",
      start_chapter: 1,
      end_chapter: 3,
      total_chapters: 3,
      checkpoint_interval: 1,
    };
    const wrapper = mountConfig({
      generationReadiness: {
        self_check: {
          status: "ready",
          message: "ready",
          coverage_pct: 100,
          missing_count: 0,
          invalid_count: 0,
          low_score_count: 0,
        },
        story_scale_health: { status: "ready", message: "ready" },
        publish_compliance: {
          status: "ready",
          message: "ready",
          score: 100,
          blocker_count: 0,
          warning_count: 0,
          qidian_issue_count: 0,
        },
        run_strategy: {
          label: "千万字长篇",
          first_run_chapters: 10,
          batch_chapters: 30,
          checkpoint_interval_chapters: 5,
          remaining_chapters: 5000,
          estimated_batches: 167,
          max_failed_chapters_before_stop: 2,
          max_consecutive_failures: 1,
          steps: [],
          executable_runs: [smokeRun],
        },
      },
    });

    await wrapper.find(".strategy-run-buttons button").trigger("click");

    expect(wrapper.emitted("start-segment")).toEqual([[smokeRun]]);
  });
});
