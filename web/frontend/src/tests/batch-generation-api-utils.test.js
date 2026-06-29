import { describe, expect, it } from "vitest";
import {
  batchListResponseData,
  batchResponseData,
} from "../utils/batchGenerationView";

describe("batchGenerationView API utils", () => {
  it("normalizes batch response envelopes", () => {
    const payload = [{ batch_id: "batch-1" }];

    expect(batchResponseData({ data: { batch_id: "batch-1" } })).toEqual({
      batch_id: "batch-1",
    });
    expect(batchResponseData({}, { fallback: true })).toEqual({
      fallback: true,
    });
    expect(batchListResponseData({ data: payload })).toBe(payload);
    expect(batchListResponseData({})).toEqual([]);
  });
});
