import { describe, expect, it } from "vitest";
import {
  presetGenresFromResponse,
  presetOptionalObjectFromResponse,
  presetResponseData,
} from "../utils/presetStoreData";

describe("presetStoreData", () => {
  it("normalizes preset responses", () => {
    const allPresets = { genres: { fantasy: { label: "玄幻" } } };

    expect(presetResponseData({ data: allPresets })).toBe(allPresets);
    expect(presetResponseData(null)).toEqual({});
    expect(presetGenresFromResponse({ data: allPresets.genres })).toEqual(
      allPresets.genres,
    );
    expect(
      presetOptionalObjectFromResponse({
        data: { template: "修仙世界" },
      }),
    ).toEqual({ template: "修仙世界" });
  });
});
