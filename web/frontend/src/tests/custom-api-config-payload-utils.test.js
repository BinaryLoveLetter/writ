import { describe, expect, it } from "vitest";
import { buildConnectionTestPayload } from "../utils/customApiConfig";

describe("customApiConfig payload utils", () => {
  it("builds connection test payloads from config state", () => {
    const config = {
      base_url: "https://api.example.test/v1",
      api_key: "local-key",
      model: "",
    };

    expect(buildConnectionTestPayload(config)).toEqual({
      api_key: "local-key",
      base_url: "https://api.example.test/v1",
      model: undefined,
    });
  });
});
