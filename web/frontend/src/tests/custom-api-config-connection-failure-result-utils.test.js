import { describe, expect, it } from "vitest";
import { createConnectionFailureResult } from "../utils/customApiConfig";

describe("customApiConfig connection failure result utils", () => {
  it("creates isolated connection failure result objects", () => {
    const failureResult = createConnectionFailureResult();

    expect(failureResult).toEqual({
      success: false,
      message: "❌ 测试请求失败，请检查网络",
      provider: null,
      available_models: [],
    });
    expect(createConnectionFailureResult()).not.toBe(failureResult);
  });
});
