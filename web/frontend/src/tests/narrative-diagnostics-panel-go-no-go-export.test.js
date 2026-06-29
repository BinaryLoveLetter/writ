import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushNarrativeDiagnosticsPromises,
  mountNarrativeDiagnosticsAfterLoad,
  queueGoNoGoExport,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel go/no-go export", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("exports the latest saved go/no-go snapshot as markdown", async () => {
    const wrapper = await mountNarrativeDiagnosticsAfterLoad(undefined, {
      snapshots: [{ id: "ngng-1", decision: "go_for_shadow_prompt_review" }],
    });
    queueGoNoGoExport();

    await wrapper.get('[data-testid="narrative-export-md"]').trigger("click");
    await flushNarrativeDiagnosticsPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go/export",
      {
        params: { format: "md" },
        silent: true,
      },
    );
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(
      wrapper.get('[data-testid="narrative-snapshot-message"]').text(),
    ).toContain("markdown");
  });
});
