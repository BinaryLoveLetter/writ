import { describe, expect, it } from "vitest";
import { characterTemplatesFromResponse } from "../utils/charactersPage";

describe("charactersPage template list response utils", () => {
  it("unwraps template list responses with empty fallback", () => {
    const templates = [{ key: "sidekick", label: "搭档" }];

    expect(characterTemplatesFromResponse({ data: templates })).toBe(templates);
    expect(characterTemplatesFromResponse({})).toEqual([]);
  });
});
