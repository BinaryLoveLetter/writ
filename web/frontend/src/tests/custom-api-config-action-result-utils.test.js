import { describe, expect, it } from "vitest";
import { providersFromResponse } from "../utils/customApiConfig";

describe("customApiConfig action result utils", () => {
  it("normalizes providers from response payloads", () => {
    const providers = [
      { name: "DeepSeek", url: "https://api.deepseek.com/v1" },
    ];

    expect(providersFromResponse({ data: providers })).toEqual(providers);
    expect(providersFromResponse({ data: { providers } })).toEqual([]);
  });
});
