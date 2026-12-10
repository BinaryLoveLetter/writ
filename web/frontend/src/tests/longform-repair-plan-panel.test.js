import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushLongformRepairPlanPromises,
  mountLongformRepairPlanAfterLoad,
  mountLongformRepairPlanPanel,
  queueGenerationReadiness,
  queueLongformRepairExecutionQueue,
  queueLongformRepairExecutionResult,
  queueLongformRepairPlan,
  queueLongformRunAdvance,
  queueLongformRunCreate,
  queueLongformRunList,
  queueLongformRunReconcile,
  queueLongformRunStatus,
  resetLongformRepairPlanMocks,
} from "./longform-repair-plan-panel-test-utils";
import {
  longformRepairPlanPayload,
  longformRunListPayload,
  longformRunReconcilePayload,
  longformRunStatusPayload,
} from "./longform-repair-plan-payloads";

describe("LongformRepairPlanPanel", () => {
  beforeEach(() => {
    resetLongformRepairPlanMocks();
  });

  it("loads and renders repair plan batches without manuscript content", async () => {
    const wrapper = await mountLongformRepairPlanAfterLoad();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/longform-repair-plan?long_serial_mode=true&limit=20",
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/longform-repair-execution-queue?long_serial_mode=true&limit=20&revision_limit=3",
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/longform-runs?limit=5",
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/longform-runs/run-1",
    );
    expect(wrapper.get('[data-testid="repair-plan-summary"]').text()).toContain(
      "阻断",
    );
    expect(
      wrapper.get('[data-testid="repair-execution-queue"]').text(),
    ).toContain("执行队列");
    expect(wrapper.text()).toContain("结构阻断修复");
    expect(wrapper.text()).toContain("修复标题重复");
    expect(wrapper.text()).toContain("manuscript.repeated_title_core");
    expect(wrapper.text()).toContain("会调用 LLM");
    expect(wrapper.text()).toContain("需选择批次");
    expect(
      wrapper.get('[data-testid="longform-run-next-action"]').text(),
    ).toContain("确认创建下一批生成任务");
    expect(
      wrapper
        .find('a[href="/api/generator/batches/{batch_id}/retry-failed"]')
        .exists(),
    ).toBe(false);
    expect(wrapper.text()).not.toContain("不应显示的正文证据");
  });

  it("emits chapter number from repair items", async () => {
    const wrapper = await mountLongformRepairPlanAfterLoad();

    await wrapper.get('[data-testid="repair-item-chapter"]').trigger("click");

    expect(wrapper.emitted("open-chapter-number")).toEqual([[41]]);
  });

  it("runs local readiness action and refreshes the plan", async () => {
    queueLongformRepairPlan();
    queueLongformRepairExecutionQueue();
    queueLongformRunList();
    queueLongformRunStatus();
    queueGenerationReadiness();
    queueLongformRepairPlan(
      longformRepairPlanPayload({
        summary: {
          ...longformRepairPlanPayload().summary,
          status: "review",
          blocker_items: 0,
          retry_allowed_after_repair: true,
        },
      }),
    );
    queueLongformRepairExecutionQueue();
    queueLongformRunList();
    queueLongformRunStatus();
    const wrapper = await mountLongformRepairPlanPanel();

    await wrapper
      .get('[data-testid="repair-action-rerun_generation_readiness"]')
      .trigger("click");
    await flushLongformRepairPlanPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/generation-readiness?long_serial_mode=true",
    );
    expect(
      wrapper.get('[data-testid="repair-action-result"]').text(),
    ).toContain("重跑生成准备度：需复核");
  });

  it("submits repair execution for local gates and refreshes queue", async () => {
    queueLongformRepairPlan();
    queueLongformRepairExecutionQueue();
    queueLongformRunList();
    queueLongformRunStatus();
    queueLongformRepairExecutionResult();
    queueLongformRepairPlan();
    queueLongformRepairExecutionQueue();
    queueLongformRunList();
    queueLongformRunStatus();
    const wrapper = await mountLongformRepairPlanPanel();

    await wrapper
      .get('[data-testid="repair-execute-local-gates"]')
      .trigger("click");
    await flushLongformRepairPlanPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/longform-repair-execution",
      expect.objectContaining({
        long_serial_mode: true,
        run_local_gates: true,
      }),
    );
    expect(
      wrapper.get('[data-testid="repair-execution-result"]').text(),
    ).toContain("执行 2 步");
  });

  it("creates and advances a longform run through guarded controls", async () => {
    queueLongformRepairPlan();
    queueLongformRepairExecutionQueue();
    queueLongformRunList(longformRunListPayload({ runs: [] }));
    queueLongformRunCreate();
    queueLongformRunList();
    queueLongformRunStatus();
    queueLongformRunAdvance();
    queueLongformRunList(
      longformRunListPayload({
        runs: [
          {
            ...longformRunListPayload().runs[0],
            status: "waiting_batch_start",
            phase: "smoke_batch_created",
            latest_batch_id: "batch-1",
          },
        ],
      }),
    );
    queueLongformRunStatus(
      longformRunStatusPayload({
        run: {
          status: "waiting_batch_start",
          phase: "smoke_batch_created",
          latest_batch_id: "batch-1",
        },
        latest_batch: {
          batch_id: "batch-1",
          status: "pending",
        },
        next_action: {
          type: "monitor_or_start_batch",
          label: "查看或启动当前生成批次",
          batch_id: "batch-1",
          requires_llm: true,
          content_included: false,
        },
      }),
    );
    const wrapper = await mountLongformRepairPlanPanel();

    expect(
      wrapper.get('[data-testid="longform-run-control"]').text(),
    ).toContain("尚未创建长跑 run");

    await wrapper.get('[data-testid="longform-run-create"]').trigger("click");
    await flushLongformRepairPlanPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/longform-runs",
      expect.objectContaining({
        long_serial_mode: true,
        advance_after_create: false,
      }),
    );

    await wrapper
      .get('[data-testid="longform-run-control"] input[type="checkbox"]')
      .setValue(true);
    await wrapper.get('[data-testid="longform-run-advance"]').trigger("click");
    await flushLongformRepairPlanPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/longform-runs/run-1/advance",
      expect.objectContaining({
        confirm_start_generation: true,
        auto_start_batch: false,
      }),
    );
    expect(wrapper.get('[data-testid="longform-run-result"]').text()).toContain(
      "批次 batch-1",
    );
  });

  it("reconciles a longform run and renders backend next action", async () => {
    queueLongformRepairPlan();
    queueLongformRepairExecutionQueue();
    queueLongformRunList();
    queueLongformRunStatus(
      longformRunStatusPayload({
        run: {
          status: "blocked",
          phase: "latest_batch_failed",
          latest_batch_id: "batch-1",
        },
        latest_batch: {
          batch_id: "batch-1",
          status: "failed",
        },
        next_action: {
          type: "batch_recovery_required",
          label: "恢复或重试失败批次",
          batch_id: "batch-1",
          batch_status: "failed",
          requires_llm: true,
          content_included: false,
        },
      }),
    );
    queueLongformRunReconcile(
      longformRunReconcilePayload({
        status: "blocked",
        reason: "terminal_batch_requires_recovery",
        latest_repair_required: true,
        run: {
          status: "blocked",
          phase: "latest_batch_failed",
          latest_batch_id: "batch-1",
        },
      }),
    );
    queueLongformRunList(
      longformRunListPayload({
        runs: [
          {
            ...longformRunListPayload().runs[0],
            status: "blocked",
            phase: "latest_batch_failed",
            latest_batch_id: "batch-1",
          },
        ],
      }),
    );
    queueLongformRunStatus(
      longformRunStatusPayload({
        run: {
          status: "blocked",
          phase: "latest_batch_failed",
          latest_batch_id: "batch-1",
        },
        latest_batch: {
          batch_id: "batch-1",
          status: "failed",
        },
        next_action: {
          type: "batch_recovery_required",
          label: "恢复或重试失败批次",
          batch_id: "batch-1",
          batch_status: "failed",
          requires_llm: true,
          content_included: false,
        },
      }),
    );
    const wrapper = await mountLongformRepairPlanPanel();

    expect(
      wrapper.get('[data-testid="longform-run-next-action"]').text(),
    ).toContain("恢复或重试失败批次");

    await wrapper
      .get('[data-testid="longform-run-reconcile"]')
      .trigger("click");
    await flushLongformRepairPlanPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/longform-runs/run-1/reconcile",
    );
    expect(wrapper.get('[data-testid="longform-run-result"]').text()).toContain(
      "巡检结果",
    );
    expect(
      wrapper.get('[data-testid="longform-run-latest-batch"]').text(),
    ).toContain("失败");
  });
});
