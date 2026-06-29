import { describe, expect, it } from "vitest";
import {
  rollbackRevisionPayload,
  selfCheckQueueParams,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView payload utils", () => {
  it("builds queue and rollback payloads", () => {
    expect(selfCheckQueueParams("run_missing_self_checks")).toEqual({
      action_type: "run_missing_self_checks",
      limit: 8,
    });
    expect(selfCheckQueueParams("revise_low_score_chapters", 3)).toEqual({
      action_type: "revise_low_score_chapters",
      limit: 3,
    });
    expect(rollbackRevisionPayload()).toEqual({ confirm_rollback: true });
  });
});
