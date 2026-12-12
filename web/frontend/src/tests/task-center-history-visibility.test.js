import { describe, expect, it } from "vitest";
import {
  flushTaskCenterPromises,
  mountTaskCenterAfterInitialLoad,
} from "./task-center-test-utils";

function terminalTask(id, overrides = {}) {
  return {
    task_id: id,
    task_type: "batch_generation",
    novel_id: "novel-1",
    status: "cancelled",
    is_terminal: true,
    progress_percent: 100,
    summary: {
      total_items: 1,
      completed_count: 0,
      failed_count: 0,
      pending_count: 0,
    },
    controls: {},
    ...overrides,
  };
}

describe("GenerationTaskCenter finished task history", () => {
  it("hides clean finished tasks until explicitly requested", async () => {
    const wrapper = await mountTaskCenterAfterInitialLoad({
      initialLoad: {
        snapshotsPayload: {
          items: [
            terminalTask("clean-cancelled"),
            terminalTask("actionable-failed", {
              status: "failed",
              summary: {
                total_items: 1,
                completed_count: 0,
                failed_items: 1,
                pending_count: 0,
              },
            }),
          ],
        },
        checkpointsPayload: [],
        eventsPayload: { events: [] },
        monitorPayload: {
          health: { level: "ok", label: "稳定", message: "暂无异常" },
          summary: {},
          attention_items: [],
          recent_problem_events: [],
        },
      },
    });

    expect(wrapper.text()).not.toContain("任务 clean-cancelled");
    expect(wrapper.text()).toContain("任务 actionab");
    expect(wrapper.text()).toContain("已隐藏 1 条已结束且无需处理的任务");

    await wrapper.get('[data-testid="toggle-finished-tasks"]').trigger("click");
    await flushTaskCenterPromises();

    expect(wrapper.text()).toContain("任务 clean-ca");
    expect(wrapper.text()).toContain("正在显示全部任务历史");
    expect(wrapper.get('[data-testid="toggle-finished-tasks"]').text()).toBe(
      "隐藏历史",
    );
  });
});
