import { describe, expect, it } from "vitest";
import { charactersFromResponse } from "../utils/charactersPage";

describe("charactersPage response utils", () => {
  it("normalizes character list responses", () => {
    const characters = [{ id: "char-1", name: "沈青" }];

    expect(charactersFromResponse({ data: characters })).toEqual(characters);
    expect(charactersFromResponse(characters)).toEqual(characters);
    expect(charactersFromResponse({ data: { items: characters } })).toEqual([]);
    expect(charactersFromResponse(null)).toEqual([]);
  });
});
