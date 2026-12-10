import { describe, expect, it } from "vitest";
import {
  formatNumber,
  modelPassed,
  readinessClass,
  readinessIcon,
  readinessLabel,
  readinessStatusText,
  runtimeChecked,
  severityLabel,
} from "../utils/vectorDiagnosticsView";

describe("vectorDiagnosticsView", () => {
  it("formats diagnostics numbers", () => {
    expect(formatNumber(null)).toBe("0");
    expect(formatNumber(1500)).toBe("1,500");
  });

  it("maps readiness state for display", () => {
    expect(readinessClass("ready")).toBe("ready");
    expect(readinessClass("degraded")).toBe("degraded");
    expect(readinessClass("not_built")).toBe("not-built");
    expect(readinessClass("missing")).toBe("unavailable");

    expect(readinessIcon("ready")).toBe("✅");
    expect(readinessStatusText("degraded")).toBe("降级");
    expect(readinessStatusText("not_built")).toBe("未构建");
    expect(readinessLabel("ready")).toContain("语义检索就绪");
  });

  it("maps runtime and suggestion labels", () => {
    expect(runtimeChecked({ model_checked: true })).toBe(true);
    expect(runtimeChecked({ model_checked: false })).toBe(false);
    expect(modelPassed({ semantic_search_ready: true })).toBe(true);
    expect(modelPassed({ semantic_search_ready: false })).toBe(false);

    expect(severityLabel("critical")).toBe("🔴 阻断");
    expect(severityLabel("warning")).toBe("🟡 警告");
    expect(severityLabel("custom")).toBe("custom");
  });
});
