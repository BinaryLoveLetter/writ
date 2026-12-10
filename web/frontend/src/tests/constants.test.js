import { describe, it, expect } from "vitest";
import { GENRE_LIST, getGenreLabel } from "../utils/constants";

describe("constants utilities", () => {
  it("GENRE_LIST should have entries", () => {
    expect(GENRE_LIST.length).toBeGreaterThan(0);
    expect(GENRE_LIST[0]).toHaveProperty("value");
    expect(GENRE_LIST[0]).toHaveProperty("label");
  });

  it("getGenreLabel should return label for known genre", () => {
    expect(getGenreLabel("urban")).toBe("都市");
    expect(getGenreLabel("fantasy")).toBe("玄幻");
  });

  it("getGenreLabel should return value for unknown genre", () => {
    expect(getGenreLabel("unknown_genre")).toBe("unknown_genre");
  });
});
