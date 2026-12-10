import { describe, expect, it } from "vitest";
import {
  formatNumber,
  issueKey,
  publishReadinessResponseData,
  reasonText,
  severityText,
  thresholdValue,
  verdictText,
} from "../utils/publishReadinessView";

describe("publishReadinessView", () => {
  it("formats summary numbers without unnecessary decimals", () => {
    expect(formatNumber(60)).toBe("60");
    expect(formatNumber(3.456)).toBe("3.5");
    expect(formatNumber(null)).toBe("0");
  });

  it("maps readiness labels with fallbacks", () => {
    expect(severityText("blocker")).toBe("阻断");
    expect(severityText("warning")).toBe("警告");
    expect(severityText("custom")).toBe("custom");
    expect(severityText("")).toBe("未知");

    expect(verdictText("pass")).toBe("可发布");
    expect(verdictText("needs_edit")).toBe("需修改");
    expect(verdictText("reject")).toBe("不可发布");
    expect(verdictText("manual")).toBe("manual");
    expect(verdictText("")).toBe("未知");
  });

  it("formats threshold values and issue keys", () => {
    expect(thresholdValue({ value: 100, unit: "percent" })).toBe("100 percent");
    expect(thresholdValue({ value: 3 })).toBe("3");
    expect(thresholdValue({ severity: "blocker" })).toBe("blocker");
    expect(
      issueKey({
        code: "chapter.low_word_count",
        chapter_number: 2,
        message: "too short",
      }),
    ).toBe("chapter.low_word_count-2-too short");
  });

  it("maps manual review sample reasons", () => {
    expect(reasonText("sample.baseline")).toBe("基线抽样");
    expect(reasonText("chapter.low_word_count")).toBe("章节偏短");
    expect(reasonText("unknown.reason")).toBe("unknown.reason");
  });

  it("normalizes publish readiness API responses", () => {
    const nestedReadiness = { verdict: "pass" };
    const flatReadiness = { verdict: "needs_edit" };
    const fallbackReadiness = { verdict: "unknown" };

    expect(publishReadinessResponseData({ data: nestedReadiness })).toBe(
      nestedReadiness,
    );
    expect(publishReadinessResponseData(flatReadiness)).toBe(flatReadiness);
    expect(publishReadinessResponseData(null, fallbackReadiness)).toBe(
      fallbackReadiness,
    );
  });
});
