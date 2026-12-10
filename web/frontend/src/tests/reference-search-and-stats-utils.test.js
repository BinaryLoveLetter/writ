import { describe, expect, it } from "vitest";
import {
  referenceListFromResponseData,
  referenceResponseData,
  referenceStatsFromResponse,
  storageStatsFromResponse,
  vectorIndexStatsFromResponse,
} from "../utils/referenceSearchAndStats";

describe("referenceSearchAndStats utils", () => {
  it("normalizes reference list responses", () => {
    const refs = [{ id: "ref-1" }];

    expect(referenceResponseData({ data: { ok: true } })).toEqual({
      ok: true,
    });
    expect(referenceListFromResponseData({ data: refs })).toEqual(refs);
    expect(referenceListFromResponseData(refs)).toEqual(refs);
    expect(referenceListFromResponseData(null)).toEqual([]);
    expect(referenceStatsFromResponse({ data: { total: 3 } })).toEqual({
      total: 3,
    });
    expect(storageStatsFromResponse({ data: { size: 1024 } })).toEqual({
      size: 1024,
    });
    expect(
      vectorIndexStatsFromResponse({ data: { indexed_count: 10 } }),
    ).toEqual({ indexed_count: 10 });
  });
});
