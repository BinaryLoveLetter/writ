import { describe, expect, it } from "vitest";
import { buildSaveConfigPayload } from "../utils/customApiConfig";

describe("customApiConfig save payload utils", () => {
  it("builds save payloads from config state", () => {
    const config = {
      base_url: "https://api.example.test/v1",
      api_key: "local-key",
      model: "",
    };

    expect(buildSaveConfigPayload(config, "custom")).toEqual({
      api_key: "local-key",
      base_url: "https://api.example.test/v1",
      model: "",
      provider: "custom",
    });
  });
});
