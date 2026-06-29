import { describe, expect, it } from "vitest";
import { generatorResponseData } from "../utils/generatorProgress";

describe("generator response envelope utils", () => {
  it("normalizes generator response envelopes", () => {
    const payload = { task_id: "task-1" };

    expect(generatorResponseData({ data: payload })).toBe(payload);
    expect(generatorResponseData({}, { fallback: true })).toEqual({
      fallback: true,
    });
  });
});
