"""Typed contracts for Narrative OS Phase A."""

from __future__ import annotations

from pydantic import BaseModel, Field


class NarrativeEntity(BaseModel):
    id: str
    novel_id: str
    entity_type: str
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    first_seen_chapter: int = 0
    status: str = "active"
    metadata: dict = Field(default_factory=dict)


class SceneSlice(BaseModel):
    id: str
    novel_id: str
    chapter_number: int
    scene_index: int
    title: str = ""
    location_entity_id: str = ""
    time_label: str = ""
    participant_entity_ids: list[str] = Field(default_factory=list)
    summary: str = ""
    start_offset: int = 0
    end_offset: int = 0
    content_hash: str = ""
    content: str = ""


class EvidenceSpan(BaseModel):
    id: str
    novel_id: str
    chapter_number: int
    scene_id: str
    start_offset: int = 0
    end_offset: int = 0
    evidence_text: str
    evidence_hash: str


class ChapterEvidenceIndexResult(BaseModel):
    novel_id: str
    chapter_number: int
    scenes_indexed: int = 0
    evidence_indexed: int = 0
    entities_touched: int = 0
    events_indexed: int = 0
    projections_updated: int = 0


class NarrativeEvent(BaseModel):
    id: str
    novel_id: str
    chapter_number: int
    scene_id: str = ""
    event_type: str
    subject_entity_id: str = ""
    object_entity_id: str = ""
    target_entity_id: str = ""
    event_time_label: str = ""
    payload: dict = Field(default_factory=dict)
    evidence_id: str = ""
    confidence: float = 1.0
    source: str = "phase_b_heuristic"


class NarrativeProjection(BaseModel):
    id: str
    novel_id: str
    projection_type: str
    entity_id: str
    chapter_number: int
    state_json: dict = Field(default_factory=dict)
    source_event_ids: list[str] = Field(default_factory=list)


class NarrativeQueryNeed(BaseModel):
    need_type: str
    entity_id: str = ""
    entity_name: str = ""
    projection_type: str = ""
    chapter_number: int = 0
    reason: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class NarrativeQueryPlan(BaseModel):
    novel_id: str
    target_chapter: int
    content_included: bool = False
    evidence_limit: int = 8
    recent_window_start: int = 1
    needs: list[NarrativeQueryNeed] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ContextEvidenceRef(BaseModel):
    evidence_id: str
    chapter_number: int
    scene_id: str = ""
    start_offset: int = 0
    end_offset: int = 0
    preview: str = ""


class NarrativeContextPack(BaseModel):
    novel_id: str
    target_chapter: int
    content_included: bool = False
    query_plan: NarrativeQueryPlan
    sections: dict = Field(default_factory=dict)
    evidence_refs: list[ContextEvidenceRef] = Field(default_factory=list)
    guards: dict = Field(default_factory=dict)


class NarrativeContextShadowReport(BaseModel):
    novel_id: str
    target_chapter: int
    audit_id: str = ""
    content_included: bool = False
    llm_calls: bool = False
    default_generation_prompt_changed: bool = False
    legacy: dict = Field(default_factory=dict)
    narrative: dict = Field(default_factory=dict)
    comparison: dict = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class NarrativeContextShadowAudit(BaseModel):
    id: str
    novel_id: str
    target_chapter: int
    legacy_estimated_tokens: int = 0
    legacy_section_count: int = 0
    narrative_estimated_preview_tokens: int = 0
    narrative_projection_count: int = 0
    narrative_retrieval_need_count: int = 0
    narrative_evidence_ref_count: int = 0
    narrative_evidence_coverage: float = 0.0
    warning_count: int = 0
    report: dict = Field(default_factory=dict)
    created_at: str = ""


class NarrativeContextShadowDrill(BaseModel):
    novel_id: str
    start_chapter: int
    end_chapter: int
    chapter_count: int = 0
    content_included: bool = False
    llm_calls: bool = False
    default_generation_prompt_changed: bool = False
    reports: list[NarrativeContextShadowReport] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class NarrativeContextShadowTrend(BaseModel):
    novel_id: str
    content_included: bool = False
    audit_count: int = 0
    chapter_count: int = 0
    summary: dict = Field(default_factory=dict)
    chapters: list[dict] = Field(default_factory=list)
    recent_audits: list[NarrativeContextShadowAudit] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class NarrativeContextPackReadiness(BaseModel):
    novel_id: str
    content_included: bool = False
    ready: bool = False
    decision: str = "blocked"
    thresholds: dict = Field(default_factory=dict)
    summary: dict = Field(default_factory=dict)
    blockers: list[dict] = Field(default_factory=list)
    warnings: list[dict] = Field(default_factory=list)
    next_actions: list[dict] = Field(default_factory=list)


class NarrativePromptAssemblyPreview(BaseModel):
    novel_id: str
    target_chapter: int
    content_included: bool = False
    llm_calls: bool = False
    default_generation_prompt_changed: bool = False
    enabled_for_generation: bool = False
    readiness: NarrativeContextPackReadiness
    sections: list[dict] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)
    blockers: list[dict] = Field(default_factory=list)
    warnings: list[dict] = Field(default_factory=list)


class NarrativeGoNoGoSnapshot(BaseModel):
    id: str
    novel_id: str
    content_included: bool = False
    llm_calls: bool = False
    default_generation_prompt_changed: bool = False
    enabled_for_generation: bool = False
    ready: bool = False
    decision: str = "no_go"
    checklist: list[dict] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)
    thresholds: dict = Field(default_factory=dict)
    created_at: str = ""


class NarrativeShadowPromptAudit(BaseModel):
    id: str
    novel_id: str
    target_chapter: int
    content_included: bool = False
    llm_calls: bool = False
    default_generation_prompt_changed: bool = False
    enabled_for_generation: bool = False
    ready: bool = False
    decision: str = "no_go"
    checklist: list[dict] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)
    thresholds: dict = Field(default_factory=dict)
    warnings: list[dict] = Field(default_factory=list)
    blockers: list[dict] = Field(default_factory=list)
    created_at: str = ""


class NarrativeShadowPromptAuditTrend(BaseModel):
    novel_id: str
    content_included: bool = False
    audit_count: int = 0
    chapter_count: int = 0
    summary: dict = Field(default_factory=dict)
    recent_audits: list[NarrativeShadowPromptAudit] = Field(default_factory=list)
