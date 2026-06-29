import { describe, expect, it } from "vitest";
import { buildEventTypeOptions } from "../utils/taskCenter";

describe("taskCenter event type option utils", () => {
  it("builds event type options from events", () => {
    expect(buildEventTypeOptions([{ event_type: "custom_event" }])).toContain(
      "custom_event",
    );
  });
});
