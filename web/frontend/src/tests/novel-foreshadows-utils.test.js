import { describe, expect, it } from "vitest";
import {
  DEFAULT_FORESHADOW,
  defaultForeshadow,
  foreshadowsFromResponse,
} from "../utils/novelForeshadows";

describe("novelForeshadows utils", () => {
  it("returns independent default foreshadow form state", () => {
    const first = defaultForeshadow();
    const second = defaultForeshadow();

    first.description = "玉佩第一次发光";

    expect(second).toEqual(DEFAULT_FORESHADOW);
    expect(second.description).toBe("");
  });

  it("normalizes foreshadow response payloads", () => {
    const foreshadows = [{ memory_key: "fs-1", description: "旧信封" }];

    expect(foreshadowsFromResponse({ data: foreshadows })).toBe(foreshadows);
    expect(foreshadowsFromResponse({}, ["fallback"])).toEqual(["fallback"]);
    expect(foreshadowsFromResponse(null)).toEqual([]);
  });
});
