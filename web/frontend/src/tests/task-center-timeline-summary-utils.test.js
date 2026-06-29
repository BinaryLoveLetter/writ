import { describe, expect, it } from "vitest";
import { buildTimelineSummary } from "../utils/taskCenter";

describe("taskCenter timeline summary utils", () => {
  it("summarizes visible timeline events against pagination totals", () => {
    expect(
      buildTimelineSummary(
        [{ severity: "info" }, { severity: "warning" }, { severity: "error" }],
        { total_count: 12 },
      ),
    ).toEqual({
      event_count: 3,
      total_event_count: 12,
      warning_count: 1,
      error_count: 1,
    });
  });
});
