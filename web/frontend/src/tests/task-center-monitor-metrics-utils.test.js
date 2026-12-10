import { describe, expect, it } from "vitest";
import { monitorMetricRows } from "../utils/taskCenter";

describe("taskCenter monitor metrics utils", () => {
  it("maps monitor summary into metric rows", () => {
    const monitorSummary = {
      summary: {
        active_tasks: 1,
        failed_tasks: 2,
        stale_tasks: 3,
        recoverable_tasks: 4,
        error_events: 5,
      },
    };

    expect(
      monitorMetricRows(monitorSummary).map((metric) => metric.value),
    ).toEqual([1, 2, 3, 4, 5]);
  });
});
