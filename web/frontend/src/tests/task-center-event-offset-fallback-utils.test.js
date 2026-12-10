import { describe, expect, it } from "vitest";
import { nextTaskEventsOffset } from "../utils/taskCenter";

describe("taskCenter event offset fallback utils", () => {
  it("falls back to current event count without a next offset", () => {
    expect(nextTaskEventsOffset({ next_offset: null }, 6)).toBe(6);
  });
});
