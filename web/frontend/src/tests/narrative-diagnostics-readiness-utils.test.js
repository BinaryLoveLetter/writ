import { describe, expect, it } from "vitest";
import {
  blockerItems,
  readinessLabel,
  warningItems,
} from "../utils/narrativeDiagnosticsView";

describe("narrativeDiagnosticsView readiness utils", () => {
  it("derives narrative readiness and issue lists", () => {
    expect(readinessLabel({ ready: true })).toBe("可进入旁路实验复核");
    expect(readinessLabel({ ready: false })).toBe("暂不满足上下文包门槛");

    expect(
      blockerItems(
        { blockers: [{ code: "missing-profile" }] },
        { blockers: [{ code: "prompt-too-long" }] },
      ),
    ).toEqual([{ code: "missing-profile" }, { code: "prompt-too-long" }]);

    expect(
      warningItems(
        { warnings: [{ code: "readiness-warning" }] },
        { warnings: [{ code: "trend-warning" }] },
        { warnings: [{ code: "prompt-warning" }] },
      ),
    ).toEqual([
      { code: "readiness-warning" },
      { code: "trend-warning" },
      { code: "prompt-warning" },
    ]);
  });
});
