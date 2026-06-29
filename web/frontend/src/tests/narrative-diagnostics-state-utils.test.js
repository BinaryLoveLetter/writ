import { describe, expect, it } from "vitest";
import {
  assignDiagnosticsState,
  normalizeDiagnosticsResponses,
  optionalShadowPromptAuditResponse,
  optionalShadowPromptTrendResponse,
  resetDiagnosticsStateRefs,
} from "../utils/narrativeDiagnosticsView";

describe("narrativeDiagnosticsView state normalization", () => {
  it("normalizes diagnostics responses with empty fallbacks", () => {
    expect(
      normalizeDiagnosticsResponses([
        { data: { data: { content_included: true } } },
        { data: { data: { ready: true } } },
        { data: { data: { warnings: ["trend"] } } },
        { data: { data: { llm_calls: false } } },
        { data: { data: { checklist: ["item"] } } },
        { data: { data: { snapshots: [{ id: "snapshot-1" }] } } },
        { data: { data: { decision: "go" } } },
        { data: { data: { audit_count: 2 } } },
      ]),
    ).toEqual({
      diagnostics: { content_included: true },
      readiness: { ready: true },
      trend: { warnings: ["trend"] },
      promptPreview: { llm_calls: false },
      goNoGoSnapshot: { checklist: ["item"] },
      snapshots: [{ id: "snapshot-1" }],
      shadowPromptLatest: { decision: "go" },
      shadowPromptTrend: { audit_count: 2 },
    });

    expect(
      normalizeDiagnosticsResponses([
        { data: {} },
        { data: {} },
        { data: {} },
        { data: {} },
        { data: {} },
        { data: {} },
        { data: {} },
        { data: {} },
      ]),
    ).toMatchObject({
      diagnostics: {},
      readiness: {},
      snapshots: [],
      shadowPromptLatest: null,
      shadowPromptTrend: {},
    });
  });

  it("assigns normalized diagnostics into refs", () => {
    const refs = {
      diagnostics: { value: {} },
      readiness: { value: {} },
      trend: { value: {} },
      promptPreview: { value: {} },
      goNoGoSnapshot: { value: {} },
      snapshots: { value: [] },
      shadowPromptLatest: { value: null },
      shadowPromptTrend: { value: {} },
      loaded: { value: false },
    };

    assignDiagnosticsState(refs, {
      diagnostics: { content_included: false },
      readiness: { ready: true },
      trend: { warning_count: 1 },
      promptPreview: { llm_calls: false },
      goNoGoSnapshot: { ready: true },
      snapshots: [{ id: "snapshot-1" }],
      shadowPromptLatest: { decision: "go" },
      shadowPromptTrend: { audit_count: 1 },
    });

    expect(refs.readiness.value).toEqual({ ready: true });
    expect(refs.snapshots.value).toEqual([{ id: "snapshot-1" }]);
    expect(refs.shadowPromptLatest.value).toEqual({ decision: "go" });
    expect(refs.loaded.value).toBe(true);

    refs.drillResult = { value: { ok: true } };
    refs.drillErrorMessage = { value: "error" };
    refs.snapshotMessage = { value: "snapshot" };
    refs.shadowPromptMessage = { value: "shadow" };
    resetDiagnosticsStateRefs(refs);

    expect(refs.loaded.value).toBe(false);
    expect(refs.diagnostics.value).toEqual({});
    expect(refs.snapshots.value).toEqual([]);
    expect(refs.shadowPromptLatest.value).toBeNull();
    expect(refs.drillErrorMessage.value).toBe("");
  });

  it("keeps shadow prompt audit 404 optional and rethrows other errors", () => {
    expect(
      optionalShadowPromptAuditResponse({ response: { status: 404 } }),
    ).toEqual({ data: { data: null } });
    expect(
      optionalShadowPromptTrendResponse({ response: { status: 404 } }).data
        .data,
    ).toMatchObject({
      content_included: false,
      audit_count: 0,
      recent_audits: [],
    });

    const error = { response: { status: 500 } };
    expect(() => optionalShadowPromptAuditResponse(error)).toThrow(error);
    expect(() => optionalShadowPromptTrendResponse(error)).toThrow(error);
  });
});
