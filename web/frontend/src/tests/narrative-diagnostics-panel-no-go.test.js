import { describe, it, expect, beforeEach } from "vitest";
import {
  mountNarrativeDiagnosticsPanel,
  queueNarrativeNoGoDiagnostics,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel no-go thresholds", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("shows no-go when readiness and audit thresholds are not met", async () => {
    queueNarrativeNoGoDiagnostics();

    const wrapper = await mountNarrativeDiagnosticsPanel();

    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "NO-GO",
    );
    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "1/3 audit",
    );
    expect(wrapper.get('[data-testid="narrative-blockers"]').text()).toContain(
      "audit_count",
    );
  });
});
