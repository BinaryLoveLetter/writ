import { describe, expect, it } from "vitest";
import { toggleGenreSelection } from "../utils/dashboardView";

describe("dashboardView genre utils", () => {
  it("toggles quick-generate genres without mutating the source list", () => {
    const genres = ["玄幻"];
    expect(toggleGenreSelection(genres, "科幻")).toEqual(["玄幻", "科幻"]);
    expect(toggleGenreSelection(genres, "玄幻")).toEqual([]);
    expect(genres).toEqual(["玄幻"]);
  });
});
