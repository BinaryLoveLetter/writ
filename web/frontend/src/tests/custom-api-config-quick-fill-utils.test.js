import { describe, expect, it } from "vitest";
import { quickFillConfig } from "../utils/customApiConfig";

describe("customApiConfig quick fill utils", () => {
  it("quick fills provider URLs while preserving the current key", () => {
    const config = {
      base_url: "https://old.example.test",
      api_key: "local-key",
      model: "old-model",
    };

    expect(
      quickFillConfig(config, {
        url: "https://api.deepseek.com/v1",
      }),
    ).toEqual({
      base_url: "https://api.deepseek.com/v1",
      api_key: "local-key",
      model: "",
    });
    expect(config.model).toBe("old-model");
  });
});
