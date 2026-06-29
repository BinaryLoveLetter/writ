import { describe, expect, it } from "vitest";
import { hasTaskEventFilters } from "../utils/taskCenter";

describe("taskCenter filter severity utils", () => {
  it("detects active severity filters", () => {
    expect(hasTaskEventFilters({ timeRange: "all", severity: "error" })).toBe(
      true,
    );
  });
});
