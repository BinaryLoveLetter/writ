import { describe, expect, it } from "vitest";
import { monitorSummaryFromResponse } from "../utils/taskCenter";

describe("taskCenter monitor response utils", () => {
  it("derives monitor summaries from response envelopes", () => {
    const monitorPayload = {
      health: { level: "warn", label: "需关注", message: "存在失败任务" },
      summary: { failed_tasks: 1 },
      attention_items: [{ task_id: "task-1" }],
    };

    expect(monitorSummaryFromResponse({ data: monitorPayload })).toEqual({
      ...monitorPayload,
      recent_problem_events: [],
      content_included: false,
    });
  });
});
