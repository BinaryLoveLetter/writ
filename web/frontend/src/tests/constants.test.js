import { describe, it, expect } from "vitest";
import {
  GENRE_LIST,
  getGenreLabel,
  getGenreValues,
  getGenreLabels,
  formatDate,
  formatRelativeTime,
} from "../utils/constants";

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

  it("getGenreValues should split comma-separated string", () => {
    expect(getGenreValues("urban, fantasy")).toEqual(["urban", "fantasy"]);
    expect(getGenreValues("")).toEqual([]);
    expect(getGenreValues(null)).toEqual([]);
  });

  it("getGenreLabels should map values to labels", () => {
    const labels = getGenreLabels("urban, romance");
    expect(labels).toEqual(["都市", "言情"]);
  });

  it("formatDate should format valid date string", () => {
    const result = formatDate("2026-04-30T12:00:00Z");
    expect(result).toBeTruthy();
    expect(typeof result).toBe("string");
  });

  it("formatDate should return empty for invalid input", () => {
    expect(formatDate("")).toBe("");
    expect(formatDate(null)).toBe("");
  });

  it("formatRelativeTime should return relative time", () => {
    const now = new Date().toISOString();
    expect(formatRelativeTime(now)).toBe("刚刚");
  });
});
