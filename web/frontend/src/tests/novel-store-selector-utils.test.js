import { describe, expect, it } from "vitest";
import { novelFromResponse, novelsFromResponse } from "../utils/novelStoreData";

describe("novelStoreData selector utils", () => {
  it("normalizes novel lists", () => {
    const novels = [{ id: "novel-1", title: "测试小说" }];

    expect(novelsFromResponse({ data: novels })).toEqual(novels);
    expect(novelsFromResponse(novels)).toEqual(novels);
    expect(novelsFromResponse({ data: { items: novels } })).toEqual([]);
  });

  it("normalizes single novel payloads", () => {
    const novel = { id: "novel-1", title: "测试小说" };

    expect(novelFromResponse({ data: novel })).toEqual(novel);
  });
});
