import { describe, expect, it } from "vitest";
import { foreshadowItemsFromResponse } from "../utils/editorNarrativeTools";

describe("editor narrative foreshadow utils", () => {
  it("normalizes foreshadow list responses", () => {
    const hooks = [{ id: "hook-1" }];

    expect(foreshadowItemsFromResponse({ data: hooks })).toEqual(hooks);
    expect(foreshadowItemsFromResponse({ hooks })).toEqual(hooks);
    expect(foreshadowItemsFromResponse({ foreshadows: hooks })).toEqual(hooks);
    expect(foreshadowItemsFromResponse(null)).toEqual([]);
  });
});
