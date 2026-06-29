import { describe, expect, it } from "vitest";
import { buildTaskEventsState } from "../utils/taskCenter";

describe("taskCenter event state pagination utils", () => {
  it("builds event state with pagination metadata", () => {
    const payload = {
      events: [
        { id: "older", created_at: "2026-05-10T00:00:00Z" },
        { id: "newer", created_at: "2026-05-11T00:00:00Z" },
      ],
      pagination: {
        limit: 6,
        offset: 0,
        returned_count: 2,
        total_count: 4,
        has_more: true,
        next_offset: 2,
      },
    };

    const state = buildTaskEventsState(payload);

    expect(state.pagination).toEqual({
      limit: 6,
      offset: 0,
      returned_count: 2,
      total_count: 4,
      has_more: true,
      next_offset: 2,
    });
  });
});
