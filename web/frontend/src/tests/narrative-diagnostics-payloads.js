export function narrativeDiagnosticsPayload() {
  return {
    content_included: false,
    summary: {
      scenes: 8,
      events: 21,
    },
  };
}

export function narrativeContextReadinessPayload() {
  return {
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
  };
}

export function narrativeContextShadowTrendPayload() {
  return {
    content_included: false,
    audit_count: 4,
    chapter_count: 4,
    summary: {
      avg_evidence_coverage: 0.75,
    },
    warnings: [],
  };
}

export function narrativePromptAssemblyPreviewPayload() {
  return {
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
  };
}

export function narrativeGoNoGoPayload() {
  return {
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
  };
}

export function narrativeGoNoGoSnapshotsPayload(snapshots = []) {
  return {
    content_included: false,
    snapshots,
  };
}

export function narrativeShadowPromptTrendPayload(shadowPromptLatest = null) {
  return {
    content_included: false,
    audit_count: shadowPromptLatest ? 1 : 0,
    chapter_count: shadowPromptLatest ? 1 : 0,
    summary: {
      avg_token_ratio: shadowPromptLatest?.summary?.token_ratio || 0,
    },
    recent_audits: shadowPromptLatest ? [shadowPromptLatest] : [],
  };
}

export function narrativeDrillResultPayload() {
  return {
    content_included: false,
    llm_calls: false,
    start_chapter: 2,
    end_chapter: 4,
    chapter_count: 3,
    summary: {
      audit_ids: ["audit-1", "audit-2", "audit-3"],
      avg_evidence_coverage: 0.8,
    },
  };
}
