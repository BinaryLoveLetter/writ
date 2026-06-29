import { describe, expect, it } from "vitest";
import {
  calibrationIssueTags,
  calibrationPayload,
} from "../utils/publishReadinessView";

describe("publishReadinessView calibration utils", () => {
  it("builds calibration payloads from form state and comma tags", () => {
    expect(calibrationIssueTags(" blocker, warning,, info ")).toEqual([
      "blocker",
      "warning",
      "info",
    ]);
    expect(
      calibrationPayload(
        {
          manual_verdict: "needs_edit",
          reviewer: "本地复核",
          notes: "只记录结论",
        },
        "rhythm.low_hook_rate, self_checks.incomplete",
      ),
    ).toEqual({
      manual_verdict: "needs_edit",
      reviewer: "本地复核",
      notes: "只记录结论",
      issue_tags: ["rhythm.low_hook_rate", "self_checks.incomplete"],
    });
  });
});
