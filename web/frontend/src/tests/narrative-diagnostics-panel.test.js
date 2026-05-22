import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import NarrativeDiagnosticsPanel from "../components/NarrativeDiagnosticsPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("NarrativeDiagnosticsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  function mockNarrativeDiagnostics() {
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            summary: {
              scenes: 8,
              events: 21,
            },
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            ready: true,
            decision: "ready_for_shadow_prompt_experiment",
            blockers: [],
            warnings: [],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            audit_count: 4,
            summary: {
              avg_evidence_coverage: 0.75,
            },
            warnings: [],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            llm_calls: false,
            default_generation_prompt_changed: false,
            enabled_for_generation: false,
            summary: {
              estimated_total_tokens: 320,
              section_count: 3,
            },
            sections: [
              {
                name: "state_projections",
                source: "narrative_projections",
                item_count: 2,
                estimated_tokens: 120,
              },
            ],
            blockers: [],
            warnings: [],
          },
        },
      });
  }

  it("loads and renders metadata-only narrative diagnostics", async () => {
    mockNarrativeDiagnostics();

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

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
    expect(wrapper.get('[data-testid="narrative-readiness"]').text()).toContain(
      "ready_for_shadow_prompt_experiment",
    );
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain("21");
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain("75%");
    expect(wrapper.get('[data-testid="narrative-guards"]').text()).toContain(
      "LLM 调用: 否",
    );
    expect(
      wrapper.get('[data-testid="narrative-prompt-sections"]').text(),
    ).toContain("state_projections");
  });
});
