import { describe, expect, it } from "vitest";
import {
  itemKey,
  percent,
  shadowPromptRatio,
  yesNo,
} from "../utils/narrativeDiagnosticsView";

describe("narrativeDiagnosticsView", () => {
  it("formats booleans, percentages, issue keys, and shadow prompt ratios", () => {
    expect(yesNo(true)).toBe("是");
    expect(yesNo(false)).toBe("否");

    expect(percent(null)).toBe("0%");
    expect(percent(0.755)).toBe("76%");

    expect(itemKey({ code: "blocked", message: "need audit" })).toBe(
      "blocked-need audit",
    );
    expect(itemKey({ type: "warning", detail: "low coverage" })).toBe(
      "warning-low coverage",
    );

    expect(
      shadowPromptRatio({ summary: { token_ratio: 0.42 } }, { summary: {} }),
    ).toBe("0.42");
    expect(
      shadowPromptRatio(null, { summary: { avg_token_ratio: 0.31 } }),
    ).toBe("0.31");
    expect(shadowPromptRatio(null, {})).toBe("0");
  });
});
