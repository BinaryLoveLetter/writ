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
            thresholds: {
              min_audits: 3,
              min_chapters: 3,
              min_avg_coverage: 0.5,
            },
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
            chapter_count: 4,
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
              status: "preview_only",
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

  function mockDrillResult() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          content_included: false,
          llm_calls: false,
          start_chapter: 2,
          end_chapter: 4,
          chapter_count: 3,
          summary: {
            audit_ids: ["audit-1", "audit-2", "audit-3"],
            avg_evidence_coverage: 0.8,
          },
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
    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "GO",
    );
    expect(wrapper.get('[data-testid="narrative-go-no-go"]').text()).toContain(
      "4/3 audit",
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

  it("runs an explicit bounded drill and refreshes diagnostics", async () => {
    mockNarrativeDiagnostics();
    mockDrillResult();
    mockNarrativeDiagnostics();

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-drill-start"]').setValue(2);
    await wrapper.get('[data-testid="narrative-drill-end"]').setValue(4);
    await wrapper.get('[data-testid="narrative-drill-evidence-limit"]').setValue(5);
    await wrapper.get('[data-testid="narrative-run-drill"]').trigger("click");
    await flushPromises();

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
    expect(wrapper.get('[data-testid="narrative-drill-result"]').text()).toContain(
      "3",
    );
    expect(wrapper.get('[data-testid="narrative-drill-result"]').text()).toContain(
      "80%",
    );
  });

  it("blocks drill ranges above the 20 chapter limit", async () => {
    mockNarrativeDiagnostics();

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-drill-start"]').setValue(1);
    await wrapper.get('[data-testid="narrative-drill-end"]').setValue(21);

    expect(wrapper.get('[data-testid="narrative-drill-validation"]').text()).toContain(
      "20",
    );
    expect(wrapper.get('[data-testid="narrative-run-drill"]').attributes("disabled")).toBeDefined();
    expect(axios.get).toHaveBeenCalledTimes(4);
  });

  it("shows no-go when readiness and audit thresholds are not met", async () => {
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            summary: {
              scenes: 2,
              events: 4,
            },
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            ready: false,
            decision: "blocked",
            thresholds: {
              min_audits: 3,
              min_chapters: 3,
              min_avg_coverage: 0.5,
            },
            blockers: [{ code: "audit_count", message: "Need more audits." }],
            warnings: [],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            audit_count: 1,
            chapter_count: 1,
            summary: {
              avg_evidence_coverage: 0.25,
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
              status: "blocked",
              estimated_total_tokens: 0,
              section_count: 0,
            },
            sections: [],
            blockers: [{ code: "readiness.blocked" }],
            warnings: [],
          },
        },
      });

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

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
