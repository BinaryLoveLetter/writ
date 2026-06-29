import { describe, expect, it } from "vitest";
import { getGenreLabels, getGenreValues } from "../utils/constants";

describe("constants genre value utilities", () => {
  it("getGenreValues should split comma-separated string", () => {
    expect(getGenreValues("urban, fantasy")).toEqual(["urban", "fantasy"]);
    expect(getGenreValues("")).toEqual([]);
    expect(getGenreValues(null)).toEqual([]);
  });

  it("getGenreLabels should map values to labels", () => {
    const labels = getGenreLabels("urban, romance");
    expect(labels).toEqual(["都市", "言情"]);
  });
});
