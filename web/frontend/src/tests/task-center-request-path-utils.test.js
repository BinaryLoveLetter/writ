import { describe, expect, it } from "vitest";
import { buildTaskEventsRequestPath } from "../utils/taskCenter";

describe("taskCenter request path utils", () => {
  it("builds default task event request paths", () => {
    expect(buildTaskEventsRequestPath()).toBe(
      "/generator/task-events?limit=6&offset=0&time_range=all",
    );
  });
});
