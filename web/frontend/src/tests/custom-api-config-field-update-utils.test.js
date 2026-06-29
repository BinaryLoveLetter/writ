import { describe, expect, it } from "vitest";
import { updateConfigField } from "../utils/customApiConfig";

describe("customApiConfig field update utils", () => {
  it("updates known config fields immutably and ignores unknown fields", () => {
    const config = {
      base_url: "https://api.example.test/v1",
      api_key: "",
      model: "model-a",
    };

    const updated = updateConfigField(config, "model", "model-b");

    expect(updated).toEqual({
      base_url: "https://api.example.test/v1",
      api_key: "",
      model: "model-b",
    });
    expect(config.model).toBe("model-a");
    expect(updateConfigField(config, "unknown", "value")).toBe(config);
  });
});
