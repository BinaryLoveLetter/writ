import { describe, expect, it } from "vitest";
import { buildTaskEventsState } from "../utils/taskCenter";

describe("taskCenter event utils", () => {
  it("builds event state with sorted events", () => {
    const payload = {
      events: [
        { id: "older", created_at: "2026-05-10T00:00:00Z" },
        { id: "newer", created_at: "2026-05-11T00:00:00Z" },
      ],
    };

    const state = buildTaskEventsState(payload);

    expect(state.events.map((event) => event.id)).toEqual(["newer", "older"]);
  });
});
