import { describe, expect, it } from "vitest";
import {
  batchCreatePayload,
  batchEstimatePayload,
} from "../utils/batchGenerationView";

describe("batchGenerationView API mutation utils", () => {
  it("builds batch estimate and create helpers", () => {
    const items = [{ novel_id: "novel-1", total_chapters: 3 }];

    expect(batchEstimatePayload(items)).toEqual({
      name: "",
      concurrency: 1,
      items,
    });
    expect(
      batchCreatePayload("夜航批次", items, { confirmLargeBatch: 1 }),
    ).toEqual({
      name: "夜航批次",
      concurrency: 1,
      items,
      confirm_large_batch: true,
    });
  });
});
