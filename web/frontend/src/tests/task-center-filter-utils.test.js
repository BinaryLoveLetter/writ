import { describe, expect, it } from "vitest";
import { hasTaskEventFilters } from "../utils/taskCenter";

describe("taskCenter filter utils", () => {
  it("does not mark all time range filters as active", () => {
    expect(hasTaskEventFilters({ timeRange: "all" })).toBe(false);
  });
});
