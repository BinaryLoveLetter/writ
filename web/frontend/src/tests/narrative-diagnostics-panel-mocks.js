import { vi } from "vitest";
import axios from "../utils/axios";
import {
  narrativeContextReadinessPayload,
  narrativeContextShadowTrendPayload,
  narrativeDiagnosticsPayload,
  narrativeDrillResultPayload,
  narrativeGoNoGoPayload,
  narrativeGoNoGoSnapshotsPayload,
  narrativePromptAssemblyPreviewPayload,
  narrativeShadowPromptTrendPayload,
} from "./narrative-diagnostics-payloads";

export function mockNarrativeDiagnostics(options = {}) {
  const snapshots = options.snapshots || [];
  const shadowPromptLatest = options.shadowPromptLatest ?? null;
  const shadowPromptTrend =
    options.shadowPromptTrend ||
    narrativeShadowPromptTrendPayload(shadowPromptLatest);
  axios.get
    .mockResolvedValueOnce({
      data: {
        data: narrativeDiagnosticsPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: narrativeContextReadinessPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: narrativeContextShadowTrendPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: narrativePromptAssemblyPreviewPayload(),
      },
    });
  axios.get.mockResolvedValueOnce({
    data: {
      data: narrativeGoNoGoPayload(),
    },
  });
  axios.get.mockResolvedValueOnce({
    data: {
      data: narrativeGoNoGoSnapshotsPayload(snapshots),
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

export function mockDrillResult() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: narrativeDrillResultPayload(),
    },
  });
}

export function shadowPromptAuditPayload(overrides = {}) {
  return {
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
    ...overrides,
  };
}

export function mockGoNoGoSnapshotSave() {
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
}

export function mockGoNoGoExport() {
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
}

export function mockShadowPromptAuditRun() {
  axios.post.mockResolvedValueOnce({
    data: {
      data: shadowPromptAuditPayload(),
    },
  });
}

export function mockShadowPromptAuditExport() {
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
}

export function mockNarrativeNoGoDiagnostics() {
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
}

export function mockUrlObjectMethods() {
  Object.defineProperty(globalThis.URL, "createObjectURL", {
    value: vi.fn(() => "blob:narrative-go-no-go"),
    configurable: true,
  });
  Object.defineProperty(globalThis.URL, "revokeObjectURL", {
    value: vi.fn(),
    configurable: true,
  });
}

export {
  narrativeContextReadinessPayload,
  narrativeContextShadowTrendPayload,
  narrativeDiagnosticsPayload,
  narrativeDrillResultPayload,
  narrativeGoNoGoPayload,
  narrativeGoNoGoSnapshotsPayload,
  narrativePromptAssemblyPreviewPayload,
  narrativeShadowPromptTrendPayload,
};
