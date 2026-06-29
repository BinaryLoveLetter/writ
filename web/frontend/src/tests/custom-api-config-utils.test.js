import { describe, expect, it } from "vitest";
import { configFromServer } from "../utils/customApiConfig";

describe("customApiConfig", () => {
  it("normalizes server config without leaking stored keys", () => {
    const serverConfig = configFromServer({
      base_url: "https://api.example.test/v1",
      model: "model-a",
      api_key: "server-key-should-not-leak",
    });

    expect(serverConfig).toEqual({
      base_url: "https://api.example.test/v1",
      api_key: "",
      model: "model-a",
    });
  });
});
