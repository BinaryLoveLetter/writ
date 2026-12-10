import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushNarrativeDiagnosticsPromises,
  mountNarrativeDiagnosticsPanel,
  queueGoNoGoSnapshotSave,
  queueNarrativeDiagnostics,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel go/no-go snapshots", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("persists the backend go/no-go snapshot on demand", async () => {
    queueNarrativeDiagnostics();
    queueGoNoGoSnapshotSave();
    queueNarrativeDiagnostics();

    const wrapper = await mountNarrativeDiagnosticsPanel();

    await wrapper
      .get('[data-testid="narrative-save-go-no-go"]')
      .trigger("click");
    await flushNarrativeDiagnosticsPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go",
      null,
      { silent: true },
    );
    expect(
      wrapper.get('[data-testid="narrative-snapshot-message"]').text(),
    ).toContain("已保存");
  });
});
