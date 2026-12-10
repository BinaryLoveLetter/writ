import { describe, expect, it } from "vitest";
import {
  normalizeMonitorPayload,
  normalizeTasksPayload,
} from "../utils/taskCenter";

describe("taskCenter task payload utils", () => {
  it("normalizes task payload arrays", () => {
    expect(
      normalizeTasksPayload([
        {
          task_id: "task-1",
          status: "completed",
          summary: { total_chapters: 3, completed_chapters: 3 },
          next_action_summary: {
            action: "phase_review",
            label: "阶段复核",
            message: "完成阶段复核后继续扩大。",
            severity: "warning",
            requires_operator_action: true,
          },
        },
      ]),
    ).toEqual([
      expect.objectContaining({
        task_id: "task-1",
        is_done: true,
        total_chapters: 3,
        completed_chapters: 3,
        next_action_summary: expect.objectContaining({
          action: "phase_review",
          label: "阶段复核",
          severity: "warning",
          requires_operator_action: true,
          content_included: false,
        }),
      }),
    ]);
  });

  it("normalizes monitor attention next action summaries", () => {
    expect(
      normalizeMonitorPayload({
        attention_items: [
          {
            task_id: "task-2",
            task_type: "generation",
            next_action_summary: {
              action: "continue_expand",
              label: "继续扩大",
              severity: "success",
              start_next_batch_allowed: true,
            },
          },
        ],
      }).attention_items,
    ).toEqual([
      expect.objectContaining({
        task_id: "task-2",
        next_action_summary: expect.objectContaining({
          action: "continue_expand",
          label: "继续扩大",
          severity: "success",
          start_next_batch_allowed: true,
          content_included: false,
        }),
      }),
    ]);
  });

  it("normalizes batch generation task metadata and fuse summaries", () => {
    expect(
      normalizeTasksPayload([
        {
          task_id: "batch-1",
          task_type: "batch_generation",
          status: "completed_with_issues",
          summary: {
            total_items: 2,
            completed_items: 0,
            failed_items: 1,
            cancelled_items: 1,
            pending_items: 0,
            fuse_tripped: true,
          },
          fuse_summary: {
            reason: "稿件结构熔断",
            trigger_chapter_number: 41,
            cancelled_pending_items: 1,
            blocker_count: 1,
            repair_plan_target:
              "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
          },
          controls: { can_retry: true },
        },
      ]),
    ).toEqual([
      expect.objectContaining({
        task_id: "batch-1",
        task_type: "batch_generation",
        is_done: true,
        total_chapters: 2,
        completed_chapters: 0,
        failed_chapters: 1,
        cancelled_items: 1,
        pending_count: 0,
        fuse_summary: expect.objectContaining({
          reason: "稿件结构熔断",
          trigger_chapter_number: 41,
          cancelled_pending_items: 1,
          repair_plan_target:
            "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
          content_included: false,
        }),
      }),
    ]);
  });
});
