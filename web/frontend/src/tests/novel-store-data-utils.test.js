import { describe, expect, it } from "vitest";
import { novelStoreResponseData } from "../utils/novelStoreData";

describe("novelStoreData", () => {
  it("normalizes novel response payloads", () => {
    const novel = { id: "novel-1", title: "测试小说" };
    const fallback = { id: "fallback" };

    expect(novelStoreResponseData({ data: novel })).toBe(novel);
    expect(novelStoreResponseData(null, fallback)).toBe(fallback);
  });
});
