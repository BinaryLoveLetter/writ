import { describe, expect, it } from "vitest";
import { hasTaskEventFilters } from "../utils/taskCenter";

describe("taskCenter filter time range utils", () => {
  it("detects active time range filters", () => {
    expect(hasTaskEventFilters({ timeRange: "24h" })).toBe(true);
  });
});
