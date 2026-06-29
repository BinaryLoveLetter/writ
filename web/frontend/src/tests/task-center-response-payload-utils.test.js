import { describe, expect, it } from "vitest";
import { taskEventsPayloadFromResponse } from "../utils/taskCenter";

describe("taskCenter response payload utils", () => {
  it("derives event payloads from response envelopes", () => {
    const eventPayload = {
      events: [{ id: "event-1", created_at: "2026-05-10T00:00:00Z" }],
      pagination: { total_count: 1 },
    };

    expect(taskEventsPayloadFromResponse({ data: eventPayload })).toBe(
      eventPayload,
    );
  });
});
