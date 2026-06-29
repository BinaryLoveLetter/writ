import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushNarrativeDiagnosticsPromises,
  latestShadowPromptAuditPayload,
  mountNarrativeDiagnosticsAfterLoad,
  queueShadowPromptAuditExport,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel shadow prompt export", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("exports the latest shadow prompt audit", async () => {
    const wrapper = await mountNarrativeDiagnosticsAfterLoad(undefined, {
      shadowPromptLatest: latestShadowPromptAuditPayload({ checklist: [] }),
    });
    queueShadowPromptAuditExport();

    await wrapper
      .get('[data-testid="narrative-shadow-prompt-export-md"]')
      .trigger("click");
    await flushNarrativeDiagnosticsPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit/export",
      {
        params: { format: "md" },
        silent: true,
      },
    );
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(
      wrapper.get('[data-testid="narrative-shadow-prompt-message"]').text(),
    ).toContain("markdown");
  });
});
