import { describe, expect, it } from "vitest";
import { generatorListResponseData } from "../utils/generatorProgress";

describe("generator list response envelope utils", () => {
  it("normalizes generator list response envelopes", () => {
    const payload = { task_id: "task-1" };

    expect(generatorListResponseData({ data: [payload] })).toEqual([payload]);
    expect(generatorListResponseData({})).toEqual([]);
  });
});
