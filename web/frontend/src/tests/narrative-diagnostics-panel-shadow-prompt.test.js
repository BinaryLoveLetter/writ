import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushNarrativeDiagnosticsPromises,
  latestShadowPromptAuditPayload,
  mountNarrativeDiagnosticsPanel,
  queueShadowPromptAuditRun,
  queueNarrativeDiagnostics,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel shadow prompt audit", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("runs and displays a shadow prompt audit on demand", async () => {
    queueNarrativeDiagnostics();
    queueShadowPromptAuditRun();
    queueNarrativeDiagnostics({
      shadowPromptLatest: latestShadowPromptAuditPayload(),
    });

    const wrapper = await mountNarrativeDiagnosticsPanel();

    await wrapper
      .get('[data-testid="narrative-run-shadow-prompt"]')
      .trigger("click");
    await flushNarrativeDiagnosticsPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit",
      null,
      {
        params: { evidence_limit: 8 },
        silent: true,
      },
    );
    expect(
      wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text(),
    ).toContain("ready_for_human_shadow_prompt_review");
    expect(
      wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text(),
    ).toContain("0.42");
  });
});
