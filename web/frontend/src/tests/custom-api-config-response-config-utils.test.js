import { describe, expect, it } from "vitest";
import { configFromResponse } from "../utils/customApiConfig";

describe("customApiConfig response config utils", () => {
  it("normalizes config from API responses", () => {
    expect(
      configFromResponse({
        data: {
          base_url: "https://api.example.test/v1",
          model: "model-a",
          api_key: "server-key-should-not-leak",
        },
      }),
    ).toEqual({
      base_url: "https://api.example.test/v1",
      api_key: "",
      model: "model-a",
    });
  });
});
