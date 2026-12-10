import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountNarrativeDiagnosticsAfterLoad,
  resetNarrativeDiagnosticsMocks,
} from "./narrative-diagnostics-panel-test-utils";

describe("NarrativeDiagnosticsPanel", () => {
  beforeEach(() => {
    resetNarrativeDiagnosticsMocks();
  });

  it("loads and renders metadata-only narrative diagnostics", async () => {
    const wrapper = await mountNarrativeDiagnosticsAfterLoad();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-diagnostics",
      {
        params: { recent_limit: 3 },
        silent: true,
      },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-context-pack-readiness",
      { silent: true },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-context-shadow/trend",
      {
        params: { limit: 20 },
        silent: true,
      },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-prompt-assembly-preview",
      { silent: true },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go",
      { silent: true },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go/snapshots",
      {
        params: { limit: 5 },
        silent: true,
      },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit",
      { silent: true },
    );
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit/trend",
      {
        params: { limit: 20 },
        silent: true,
      },
    );
    expect(wrapper.get('[data-testid="narrative-readiness"]').text()).toContain(
      "ready_for_shadow_prompt_experiment",
    );
    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "GO",
    );
    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "4/3 audit",
    );
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain(
      "21",
    );
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain(
      "75%",
    );
    expect(wrapper.get('[data-testid="narrative-guards"]').text()).toContain(
      "LLM 调用: 否",
    );
    expect(
      wrapper.get('[data-testid="narrative-prompt-sections"]').text(),
    ).toContain("state_projections");
    expect(
      wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text(),
    ).toContain("not_run");
  });
});
