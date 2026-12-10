import { describe, expect, it } from "vitest";
import { buildTaskEventsState } from "../utils/taskCenter";

describe("taskCenter event append utils", () => {
  it("appends normalized events after the current event list", () => {
    const currentEvents = [
      { id: "newer", created_at: "2026-05-11T00:00:00Z" },
      { id: "older", created_at: "2026-05-10T00:00:00Z" },
    ];

    expect(
      buildTaskEventsState(
        { events: [{ id: "next", created_at: "2026-05-09T00:00:00Z" }] },
        currentEvents,
        { append: true },
      ).events.map((event) => event.id),
    ).toEqual(["newer", "older", "next"]);
  });
});
