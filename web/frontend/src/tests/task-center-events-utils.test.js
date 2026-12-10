import { describe, expect, it } from "vitest";
import { buildTaskEventsState } from "../utils/taskCenter";

describe("taskCenter event utils", () => {
  it("builds event state with sorted events", () => {
    const payload = {
      events: [
        { id: "older", created_at: "2026-05-10T00:00:00Z" },
        { id: "newer", created_at: "2026-05-11T00:00:00Z" },
      ],
    };

    const state = buildTaskEventsState(payload);

    expect(state.events.map((event) => event.id)).toEqual(["newer", "older"]);
  });

  it("normalizes batch generation fuse event summaries", () => {
    const state = buildTaskEventsState({
      events: [
        {
          id: "batch-fuse",
          task_type: "batch_generation",
          event_type: "batch_integrity_fuse_tripped",
          created_at: "2026-05-11T00:00:00Z",
          fuse_summary: {
            reason: "稿件结构熔断",
            trigger_chapter_number: 41,
            completed_chapter_count: 41,
            cancelled_pending_items: 2,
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
            issue_codes: ["manuscript.low_progress_signal"],
          },
        },
      ],
    });

    expect(state.events[0]).toEqual(
      expect.objectContaining({
        id: "batch-fuse",
        task_type: "batch_generation",
        fuse_summary: expect.objectContaining({
          reason: "稿件结构熔断",
          trigger_chapter_number: 41,
          cancelled_pending_items: 2,
          repair_plan_target:
            "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
          content_included: false,
        }),
        repair_summary: expect.objectContaining({
          novel_id: "novel-1",
          blocker_count: 1,
          issue_codes: ["manuscript.low_progress_signal"],
          content_included: false,
        }),
      }),
    );
  });

  it("drops unsafe repair targets from event summaries", () => {
    const state = buildTaskEventsState({
      events: [
        {
          id: "unsafe",
          repair_summary: {
            repair_plan_target:
              "/api/novels/novel-1/longform-repair-plan?token=secret",
          },
        },
      ],
    });

    expect(state.events[0].repair_summary).toBeNull();
  });
});
