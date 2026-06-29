import { describe, expect, it } from "vitest";
import { customApiSuccessResultFromResponse } from "../utils/customApiConfig";

describe("customApiConfig success result utils", () => {
  it("normalizes successful and failed CustomAPI action results", () => {
    expect(
      customApiSuccessResultFromResponse({
        success: true,
        data: { provider: "deepseek", message: "连接成功" },
      }),
    ).toEqual({
      provider: "deepseek",
      message: "连接成功",
      success: true,
    });
    expect(
      customApiSuccessResultFromResponse(
        { success: false, data: { message: "保存失败" } },
        false,
      ),
    ).toEqual({
      message: "保存失败",
      success: false,
    });
  });
});
