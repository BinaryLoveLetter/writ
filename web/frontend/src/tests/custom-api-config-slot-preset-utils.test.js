import { describe, expect, it } from "vitest";
import { applyProviderPreset, createEmptySlot } from "../utils/customApiConfig";

describe("customApiConfig slot preset utils", () => {
  it("creates slots and applies provider presets", () => {
    const slot = createEmptySlot();
    expect(slot).toEqual({
      api_key: "",
      model: "",
      base_url: "",
      provider: "",
      rate_limit: 10,
    });

    slot.provider = "moonshot";
    applyProviderPreset(slot);

    expect(slot.model).toBe("moonshot-v1-8k");
    expect(slot.base_url).toBe("https://api.moonshot.cn/v1");
  });
});
