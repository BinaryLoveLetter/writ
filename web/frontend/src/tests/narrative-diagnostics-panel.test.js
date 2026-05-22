import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import NarrativeDiagnosticsPanel from "../components/NarrativeDiagnosticsPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("NarrativeDiagnosticsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    Object.defineProperty(globalThis.URL, "createObjectURL", {
      value: vi.fn(() => "blob:narrative-go-no-go"),
      configurable: true,
    });
    Object.defineProperty(globalThis.URL, "revokeObjectURL", {
      value: vi.fn(),
      configurable: true,
    });
  });

  function mockNarrativeDiagnostics(options = {}) {
    const snapshots = options.snapshots || [];
    const shadowPromptLatest = options.shadowPromptLatest ?? null;
    const shadowPromptTrend = options.shadowPromptTrend || {
      content_included: false,
      audit_count: shadowPromptLatest ? 1 : 0,
      chapter_count: shadowPromptLatest ? 1 : 0,
      summary: {
        avg_token_ratio: shadowPromptLatest?.summary?.token_ratio || 0,
      },
      recent_audits: shadowPromptLatest ? [shadowPromptLatest] : [],
    };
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
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          content_included: false,
          ready: true,
          decision: "go_for_shadow_prompt_review",
          checklist: [
            {
              code: "audit_count",
              label: "Audit sample count",
              passed: true,
              detail: "4/3 audit",
            },
            {
              code: "guards",
              label: "Safety guards",
              passed: true,
              detail: "no content",
            },
          ],
        },
      },
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          content_included: false,
          snapshots,
        },
      },
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: shadowPromptLatest,
      },
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: shadowPromptTrend,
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
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain("21");
    expect(wrapper.get('[data-testid="narrative-stats"]').text()).toContain("75%");
    expect(wrapper.get('[data-testid="narrative-guards"]').text()).toContain(
      "LLM 调用: 否",
    );
    expect(
      wrapper.get('[data-testid="narrative-prompt-sections"]').text(),
    ).toContain("state_projections");
    expect(wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text()).toContain(
      "not_run",
    );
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
    expect(axios.get).toHaveBeenCalledTimes(8);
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
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            ready: false,
            decision: "no_go",
            checklist: [
              {
                code: "audit_count",
                label: "Audit sample count",
                passed: false,
                detail: "1/3 audit",
              },
            ],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            snapshots: [],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: null,
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            content_included: false,
            audit_count: 0,
            chapter_count: 0,
            summary: {},
            recent_audits: [],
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

  it("persists the backend go/no-go snapshot on demand", async () => {
    mockNarrativeDiagnostics();
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          content_included: false,
          ready: true,
          decision: "go_for_shadow_prompt_review",
          checklist: [],
        },
      },
    });
    mockNarrativeDiagnostics();

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-save-go-no-go"]').trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go",
      null,
      { silent: true },
    );
    expect(wrapper.get('[data-testid="narrative-snapshot-message"]').text()).toContain(
      "已保存",
    );
  });

  it("exports the latest saved go/no-go snapshot as markdown", async () => {
    mockNarrativeDiagnostics({
      snapshots: [{ id: "ngng-1", decision: "go_for_shadow_prompt_review" }],
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          format: "markdown",
          filename: "narrative-go-no-go.md",
          content_type: "text/markdown; charset=utf-8",
          content: "# Narrative OS Go/No-Go Snapshot",
          content_included: false,
        },
      },
    });

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-export-md"]').trigger("click");
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-go-no-go/export",
      {
        params: { format: "md" },
        silent: true,
      },
    );
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(wrapper.get('[data-testid="narrative-snapshot-message"]').text()).toContain(
      "markdown",
    );
  });

  it("runs and displays a shadow prompt audit on demand", async () => {
    mockNarrativeDiagnostics();
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          id: "nspa-1",
          content_included: false,
          llm_calls: false,
          default_generation_prompt_changed: false,
          enabled_for_generation: false,
          ready: true,
          decision: "ready_for_human_shadow_prompt_review",
          summary: {
            token_ratio: 0.42,
            warning_count: 0,
          },
          checklist: [
            {
              code: "guards",
              label: "Safety guards",
              passed: true,
              detail: "no content",
            },
          ],
        },
      },
    });
    mockNarrativeDiagnostics({
      shadowPromptLatest: {
        id: "nspa-1",
        ready: true,
        decision: "ready_for_human_shadow_prompt_review",
        summary: { token_ratio: 0.42, warning_count: 0 },
        checklist: [
          {
            code: "guards",
            label: "Safety guards",
            passed: true,
            detail: "no content",
          },
        ],
      },
    });

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-run-shadow-prompt"]').trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit",
      null,
      {
        params: { evidence_limit: 8 },
        silent: true,
      },
    );
    expect(wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text()).toContain(
      "ready_for_human_shadow_prompt_review",
    );
    expect(wrapper.get('[data-testid="narrative-shadow-prompt-panel"]').text()).toContain(
      "0.42",
    );
  });

  it("exports the latest shadow prompt audit", async () => {
    mockNarrativeDiagnostics({
      shadowPromptLatest: {
        id: "nspa-1",
        ready: true,
        decision: "ready_for_human_shadow_prompt_review",
        summary: { token_ratio: 0.42, warning_count: 0 },
        checklist: [],
      },
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          format: "markdown",
          filename: "narrative-shadow-prompt-audit.md",
          content_type: "text/markdown; charset=utf-8",
          content: "# Narrative OS Shadow Prompt Audit",
          content_included: false,
        },
      },
    });

    const wrapper = mount(NarrativeDiagnosticsPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper.get('[data-testid="narrative-shadow-prompt-export-md"]').trigger("click");
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/narrative-shadow-prompt-audit/export",
      {
        params: { format: "md" },
        silent: true,
      },
    );
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(wrapper.get('[data-testid="narrative-shadow-prompt-message"]').text()).toContain(
      "markdown",
    );
  });
});
