import { describe, expect, it } from "vitest";
import { detectProviderFromUrl } from "../utils/customApiConfig";

describe("customApiConfig provider utils", () => {
  it("detects providers from base URLs", () => {
    expect(detectProviderFromUrl("")).toBe("unknown");
    expect(detectProviderFromUrl("https://api.openai.com/v1")).toBe("openai");
    expect(detectProviderFromUrl("https://api.anthropic.com")).toBe(
      "anthropic",
    );
    expect(detectProviderFromUrl("https://api.deepseek.com/v1")).toBe(
      "deepseek",
    );
    expect(detectProviderFromUrl("https://dashscope.aliyuncs.com/path")).toBe(
      "dashscope",
    );
    expect(detectProviderFromUrl("https://example.test/v1")).toBe("custom");
  });
});
