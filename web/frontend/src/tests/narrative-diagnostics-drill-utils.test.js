import { describe, expect, it } from "vitest";
import {
  drillRangeSize,
  drillValidationMessage,
} from "../utils/narrativeDiagnosticsView";

describe("narrativeDiagnosticsView drill utils", () => {
  it("validates bounded narrative drill ranges", () => {
    expect(drillRangeSize(2, 4)).toBe(3);
    expect(drillRangeSize("x", 4)).toBe(0);

    expect(drillValidationMessage(1, 20, 8)).toBe("");
    expect(drillValidationMessage(0, 3, 8)).toBe("起始章必须大于等于 1。");
    expect(drillValidationMessage(1, 0, 8)).toBe("结束章必须大于等于 1。");
    expect(drillValidationMessage(5, 3, 8)).toBe("结束章不能小于起始章。");
    expect(drillValidationMessage(1, 21, 8)).toBe("单次 drill 最多 20 章。");
    expect(drillValidationMessage(1, 3, 21)).toBe("证据上限必须在 1-20 之间。");
  });
});
