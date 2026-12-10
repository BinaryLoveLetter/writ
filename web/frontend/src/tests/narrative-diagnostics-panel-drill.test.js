import { describe, it, expect, beforeEach } from "vitest";
import NarrativeDrillPanel from "../components/narrative-diagnostics/NarrativeDrillPanel.vue";
import {
  axios,
  flushNarrativeDiagnosticsPromises,
  mountNarrativeDiagnosticsPanel,
  queueDrillResult,
  queueNarrativeDiagnostics,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel bounded drill", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("runs an explicit bounded drill and refreshes diagnostics", async () => {
    queueNarrativeDiagnostics();
    queueDrillResult();
    queueNarrativeDiagnostics();
    const wrapper = await mountNarrativeDiagnosticsPanel();

    expect(wrapper.getComponent(NarrativeDrillPanel).props("canRun")).toBe(
      true,
    );
    await wrapper.get('[data-testid="narrative-drill-start"]').setValue(2);
    await wrapper.get('[data-testid="narrative-drill-end"]').setValue(4);
    await wrapper
      .get('[data-testid="narrative-drill-evidence-limit"]')
      .setValue(5);
    await wrapper.get('[data-testid="narrative-run-drill"]').trigger("click");
    await flushNarrativeDiagnosticsPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-context-shadow/drill",
      {
        params: {
          start_chapter: 2,
          end_chapter: 4,
          evidence_limit: 5,
        },
        silent: true,
      },
    );
    expect(
      wrapper.get('[data-testid="narrative-drill-result"]').text(),
    ).toContain("3");
    expect(
      wrapper.get('[data-testid="narrative-drill-result"]').text(),
    ).toContain("80%");
  });
});
