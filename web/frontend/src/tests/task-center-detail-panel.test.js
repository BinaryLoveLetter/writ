import { mount } from "@vue/test-utils";
import { describe, it, expect, beforeEach } from "vitest";
import TaskDetailPanel from "../components/task-center/TaskDetailPanel.vue";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueRevisionBatchTaskDetail,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter detail panel", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("loads metadata-only revision batch detail from task snapshots", async () => {
    queueTaskCenterInitialLoad();
    queueRevisionBatchTaskDetail();

    const wrapper = await mountTaskCenter();

    const detailButtons = wrapper
      .findAll("button")
      .filter((button) => button.text() === "查看详情");
    await detailButtons[1].trigger("click");
    await flushTaskCenterPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/task-snapshots/low_score_revision_batch/rev-batch-1",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "第二章",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "失败",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "RuntimeError: details redacted",
    );
    expect(
      wrapper.get('[data-testid="task-detail-panel"]').text(),
    ).not.toContain("正文");
  });
});

describe("TaskDetailPanel", () => {
  it("renders batch generation item details and fuse event metadata", () => {
    const wrapper = mount(TaskDetailPanel, {
      props: {
        taskId: "batch-1",
        taskType: "batch_generation",
        detailItems: [
          {
            item_id: "item-1",
            novel_id: "novel-1",
            status: "failed",
            order_index: 0,
            total_chapters: 8,
            completed_chapter_count: 2,
            failed_chapter_count: 0,
            runtime_integrity_check_interval: 2,
            export_status: "blocked",
            error_summary: "稿件结构熔断",
          },
          {
            item_id: "item-2",
            novel_id: "novel-2",
            status: "cancelled",
            order_index: 1,
            total_chapters: 8,
            completed_chapter_count: 0,
            runtime_integrity_check_interval: 2,
            error_summary: "稿件结构熔断",
          },
        ],
        generationEvents: [
          {
            id: "event-1",
            event_type: "batch_integrity_fuse_tripped",
            severity: "error",
            message: "批次已熔断",
            fuse_summary: {
              reason: "稿件结构熔断",
              trigger_chapter_number: 2,
              completed_chapter_count: 2,
              runtime_integrity_check_interval: 2,
              cancelled_pending_items: 1,
              blocker_count: 1,
              repair_plan_target:
                "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
            },
            repair_summary: {
              reason: "仍有结构 blocker",
              novel_id: "novel-1",
              repair_plan_target:
                "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
              blocker_count: 1,
            },
          },
        ],
      },
    });

    const text = wrapper.text();

    expect(text).toContain("批次作品 2");
    expect(text).toContain("失败 1");
    expect(text).toContain("已取消 1");
    expect(text).toContain("novel-1");
    expect(text).toContain("novel-2");
    expect(text).toContain("熔断间隔 2 章");
    expect(text).toContain("blocked");
    expect(text).toContain("批次事件");
    expect(text).toContain("批次熔断");
    expect(text).toContain("触发章节 #2");
    expect(text).toContain("已取消剩余 1 个条目");
    expect(text).toContain("修复计划");
    expect(wrapper.get("a.repair-link").attributes("href")).toBe(
      "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
    );
  });
});
