import { describe, expect, it } from "vitest";
import {
  createDefaultConfig,
  createEmptyTestResult,
} from "../utils/customApiConfig";

describe("customApiConfig default state utils", () => {
  it("creates isolated default state objects", () => {
    const config = createDefaultConfig();
    const testResult = createEmptyTestResult();

    expect(config).toEqual({ base_url: "", api_key: "", model: "" });
    expect(testResult).toEqual({
      success: false,
      message: "",
      provider: null,
      available_models: [],
    });

    expect(createDefaultConfig()).not.toBe(config);
    expect(createEmptyTestResult()).not.toBe(testResult);
  });
});
