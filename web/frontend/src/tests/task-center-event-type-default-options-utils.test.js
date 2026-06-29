import { describe, expect, it } from "vitest";
import { buildEventTypeOptions } from "../utils/taskCenter";

describe("taskCenter event type default option utils", () => {
  it("includes default event type options without events", () => {
    expect(buildEventTypeOptions([])).toContain("task_started");
  });
});
