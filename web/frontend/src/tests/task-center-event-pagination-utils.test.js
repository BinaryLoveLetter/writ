import { describe, expect, it } from "vitest";
import { defaultTaskEventPagination } from "../utils/taskCenter";

describe("taskCenter event pagination utils", () => {
  it("builds default task event pagination", () => {
    expect(defaultTaskEventPagination()).toEqual({
      limit: 6,
      offset: 0,
      returned_count: 0,
      total_count: 0,
      has_more: false,
      next_offset: null,
    });
  });
});
