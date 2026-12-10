import { describe, expect, it } from "vitest";
import {
  applyProviderPresetAt,
  appendEmptySlot,
  buildCrossProviderPayload,
  removeSlotAt,
  totalSlotThroughput,
  validApiKeySlots,
  validSlotCount,
} from "../utils/customApiConfig";

describe("customApiConfig slot utils", () => {
  it("builds a sanitized cross-provider payload", () => {
    const slots = [
      {
        api_key: "  key-a  ",
        model: "",
        base_url: "",
        provider: "",
        rate_limit: 0,
      },
      { api_key: "", model: "unused", base_url: "unused", provider: "unused" },
    ];

    expect(validApiKeySlots(slots)).toHaveLength(1);
    expect(buildCrossProviderPayload(slots)).toEqual({
      slots: [
        {
          api_key: "key-a",
          model: null,
          base_url: null,
          provider: null,
          rate_limit: 10,
        },
      ],
      default_rate_limit: 10,
    });
  });

  it("summarizes slot throughput and valid key count", () => {
    const slots = [
      { api_key: "slot-a", rate_limit: 5 },
      { api_key: "   ", rate_limit: 0 },
      { api_key: "slot-c" },
    ];

    expect(totalSlotThroughput(slots)).toBe(25);
    expect(validSlotCount(slots)).toBe(2);
  });

  it("updates slot lists without mutating the source array", () => {
    const source = [
      { api_key: "slot-a", provider: "openai", model: "", base_url: "" },
      { api_key: "slot-b", provider: "moonshot", model: "", base_url: "" },
    ];

    const appended = appendEmptySlot(source);
    expect(appended).toHaveLength(3);
    expect(source).toHaveLength(2);

    const removed = removeSlotAt(source, 0);
    expect(removed).toEqual([source[1]]);
    expect(source).toHaveLength(2);

    const applied = applyProviderPresetAt(source, 1);
    expect(applied[1]).toMatchObject({
      model: "moonshot-v1-8k",
      base_url: "https://api.moonshot.cn/v1",
    });
    expect(source[1].model).toBe("");
  });
});
