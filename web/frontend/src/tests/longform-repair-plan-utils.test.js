import { describe, expect, it } from "vitest";
import {
  apiRequestPathFromRepairTarget,
  canRunLocalRepairAction,
  flattenRepairPlanItems,
  hasRepairExecutionStep,
  isConcreteRepairTarget,
  longformRepairPlanResponseData,
  repairExecutionStepStatusText,
  normalizeRepairTarget,
  repairTargetText,
} from "../utils/longformRepairPlanView";
import {
  longformRepairExecutionQueuePayload,
  longformRepairPlanPayload,
} from "./longform-repair-plan-payloads";

describe("longformRepairPlanView", () => {
  it("unwraps response envelopes and flattens repair items", () => {
    const payload = longformRepairPlanPayload();

    expect(longformRepairPlanResponseData({ data: payload })).toBe(payload);
    expect(flattenRepairPlanItems(payload)).toHaveLength(3);
  });

  it("filters unsafe repair targets", () => {
    expect(
      normalizeRepairTarget(
        "/api/novels/novel-1/longform-repair-plan?token=secret",
      ),
    ).toBe("");
    expect(normalizeRepairTarget("https://example.com/api")).toBe("");
    expect(normalizeRepairTarget("//example.com/api")).toBe("");
    expect(normalizeRepairTarget("/api/novels/novel-1/publish-readiness")).toBe(
      "/api/novels/novel-1/publish-readiness",
    );
  });

  it("derives executable local API request paths", () => {
    expect(
      apiRequestPathFromRepairTarget(
        "/api/novels/novel-1/generation-readiness?long_serial_mode=true",
      ),
    ).toBe("/novels/novel-1/generation-readiness?long_serial_mode=true");
    expect(
      apiRequestPathFromRepairTarget(
        "/api/generator/batches/{batch_id}/retry-failed",
      ),
    ).toBe("");
    expect(
      isConcreteRepairTarget("/api/generator/batches/{batch_id}/retry-failed"),
    ).toBe(false);
    expect(
      repairTargetText("/api/generator/batches/{batch_id}/retry-failed"),
    ).toBe("需选择批次");
  });

  it("allows only no-LLM readiness reruns as direct actions", () => {
    expect(
      canRunLocalRepairAction({
        type: "rerun_generation_readiness",
        target: "/api/novels/novel-1/generation-readiness",
        requires_llm: false,
      }),
    ).toBe(true);
    expect(
      canRunLocalRepairAction({
        type: "retry_failed_batch_after_guard_passes",
        target: "/api/generator/batches/{batch_id}/retry-failed",
        requires_llm: true,
      }),
    ).toBe(false);
  });

  it("reads execution queue steps", () => {
    const queue = longformRepairExecutionQueuePayload();

    expect(
      hasRepairExecutionStep(queue, "prepare_low_score_revision_batch"),
    ).toBe(true);
    expect(repairExecutionStepStatusText("awaiting_confirmation")).toBe(
      "待确认",
    );
  });
});
