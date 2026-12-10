import { describe, expect, it } from "vitest";
import { formatDashboardTotalWords } from "../utils/dashboardView";

describe("dashboard total words utils", () => {
  it("formats total words", () => {
    expect(formatDashboardTotalWords(9980)).toBe("9,980");
    expect(formatDashboardTotalWords(12345)).toBe("1.2万");
  });
});
