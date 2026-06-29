import { describe, expect, it } from "vitest";
import { formatDate, formatRelativeTime } from "../utils/constants";

describe("constants date format utilities", () => {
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
