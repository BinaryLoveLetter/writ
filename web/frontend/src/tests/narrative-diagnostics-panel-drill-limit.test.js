import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountNarrativeDiagnosticsAfterLoad,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel drill limit", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("blocks drill ranges above the 20 chapter limit", async () => {
    const wrapper = await mountNarrativeDiagnosticsAfterLoad();

    await wrapper.get('[data-testid="narrative-drill-start"]').setValue(1);
    await wrapper.get('[data-testid="narrative-drill-end"]').setValue(21);

    expect(
      wrapper.get('[data-testid="narrative-drill-validation"]').text(),
    ).toContain("20");
    expect(
      wrapper.get('[data-testid="narrative-run-drill"]').attributes("disabled"),
    ).toBeDefined();
    expect(axios.get).toHaveBeenCalledTimes(8);
  });
});
