import { describe, expect, it } from "vitest";
import { nextTaskEventsOffset } from "../utils/taskCenter";

describe("taskCenter event offset utils", () => {
  it("uses pagination next offset when present", () => {
    expect(nextTaskEventsOffset({ next_offset: 18 }, 6)).toBe(18);
  });
});
