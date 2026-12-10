import { describe, expect, it } from "vitest";
import {
  semanticSearchPayload,
  smartSearchPayload,
} from "../utils/referenceSearchAndStats";

describe("reference search utils", () => {
  it("builds search payloads", () => {
    expect(smartSearchPayload("悬疑伏笔")).toEqual({
      query: "悬疑伏笔",
      limit: 20,
    });
    expect(smartSearchPayload("悬疑伏笔", 5)).toEqual({
      query: "悬疑伏笔",
      limit: 5,
    });
    expect(semanticSearchPayload("  角色动机  ")).toEqual({
      query: "角色动机",
      top_k: 20,
    });
    expect(semanticSearchPayload("角色动机", 8)).toEqual({
      query: "角色动机",
      top_k: 8,
    });
  });
});
