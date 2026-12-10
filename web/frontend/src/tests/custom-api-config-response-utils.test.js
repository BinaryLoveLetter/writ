import { describe, expect, it } from "vitest";
import { customApiResponseData } from "../utils/customApiConfig";

describe("customApiConfig response utils", () => {
  it("normalizes CustomAPI response payloads", () => {
    const nestedPayload = { message: "配置保存成功" };
    const flatPayload = { message: "已生效" };
    const fallbackPayload = { message: "fallback" };

    expect(customApiResponseData({ data: nestedPayload })).toBe(nestedPayload);
    expect(customApiResponseData(flatPayload)).toBe(flatPayload);
    expect(customApiResponseData(null, fallbackPayload)).toBe(fallbackPayload);
  });
});
