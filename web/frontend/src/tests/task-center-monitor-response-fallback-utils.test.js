import { describe, expect, it } from "vitest";
import { monitorSummaryFromResponse } from "../utils/taskCenter";

describe("taskCenter monitor response fallback utils", () => {
  it("derives default monitor summaries from empty responses", () => {
    expect(monitorSummaryFromResponse(null)).toEqual({
      health: {
        level: "ok",
        label: "稳定",
        message: "暂无需要处理的后台任务",
      },
      summary: {},
      attention_items: [],
      recent_problem_events: [],
      content_included: false,
    });
  });
});
