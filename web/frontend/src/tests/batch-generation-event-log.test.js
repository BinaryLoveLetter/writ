import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import BatchEventLog from "../components/batch-generation/BatchEventLog.vue";

describe("BatchEventLog", () => {
  it("renders repair plan link for retry-blocked events without evidence", () => {
    const wrapper = mount(BatchEventLog, {
      props: {
        events: [
          {
            id: "event-1",
            event_type: "batch_retry_blocked",
            severity: "error",
            message: "重试前完整性预检阻断",
            created_at: "2026-05-11T00:00:00Z",
            payload: {
              reason: "仍有结构 blocker",
              blocked_novels: [
                {
                  novel_id: "novel-1",
                  blocker_count: 1,
                  repair_plan_target:
                    "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
                  issues: [
                    {
                      code: "manuscript.low_progress_signal",
                      evidence: "不应显示的正文证据",
                    },
                  ],
                },
              ],
            },
          },
        ],
      },
    });

    expect(wrapper.text()).toContain("修复计划");
    expect(wrapper.text()).not.toContain("不应显示的正文证据");
    expect(wrapper.get("a.repair-link").attributes("href")).toBe(
      "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
    );
  });
});
