import { describe, expect, it } from "vitest";
import { taskEventsPayloadFromResponse } from "../utils/taskCenter";

describe("taskCenter response payload fallback utils", () => {
  it("uses fallback event payloads for empty responses", () => {
    expect(taskEventsPayloadFromResponse(null)).toEqual({});
  });
});
