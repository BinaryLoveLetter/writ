"""Evidence persistence for Narrative OS Phase A."""

from __future__ import annotations

import hashlib
import json
import logging

from web.database import execute_query

from .contracts import ChapterEvidenceIndexResult, EvidenceSpan, SceneSlice
from .entity_registry import register_detected_entities, register_existing_characters
from .event_store import clear_chapter_events, save_events
from .fact_extractor import extract_events_for_chapter
from .projection_store import update_projections_from_events
from .scene_segmenter import segment_chapter

logger = logging.getLogger(__name__)


def _hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _evidence_id(novel_id: str, chapter_number: int, scene_id: str, evidence_hash: str) -> str:
    raw = f"{novel_id}:{chapter_number}:{scene_id}:{evidence_hash}".encode("utf-8")
    return f"ev_{hashlib.sha1(raw).hexdigest()[:24]}"


def _json_dump(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _save_scene(scene: SceneSlice) -> None:
    execute_query(
        """INSERT OR REPLACE INTO narrative_scenes
           (id, novel_id, chapter_number, scene_index, title, location_entity_id,
            time_label, participant_entity_ids, summary, start_offset, end_offset, content_hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            scene.id,
            scene.novel_id,
            scene.chapter_number,
            scene.scene_index,
            scene.title,
            scene.location_entity_id,
            scene.time_label,
            _json_dump(scene.participant_entity_ids),
            scene.summary,
            scene.start_offset,
            scene.end_offset,
            scene.content_hash,
        ),
    )


def _save_evidence(span: EvidenceSpan) -> None:
    execute_query(
        """INSERT OR REPLACE INTO narrative_evidence
           (id, novel_id, chapter_number, scene_id, start_offset, end_offset, evidence_text, evidence_hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            span.id,
            span.novel_id,
            span.chapter_number,
            span.scene_id,
            span.start_offset,
            span.end_offset,
            span.evidence_text,
            span.evidence_hash,
        ),
    )


def _scene_to_evidence(scene: SceneSlice) -> EvidenceSpan:
    text = scene.content.strip()
    evidence_hash = _hash(text)
    return EvidenceSpan(
        id=_evidence_id(scene.novel_id, scene.chapter_number, scene.id, evidence_hash),
        novel_id=scene.novel_id,
        chapter_number=scene.chapter_number,
        scene_id=scene.id,
        start_offset=scene.start_offset,
        end_offset=scene.end_offset,
        evidence_text=text,
        evidence_hash=evidence_hash,
    )


def index_chapter_evidence(novel_id: str, chapter_number: int, content: str) -> ChapterEvidenceIndexResult:
    """Index chapter scenes, evidence spans, and Phase A entities.

    This is intentionally deterministic and side-effect isolated. Re-indexing a
    chapter clears that chapter's previous scenes/evidence, then recreates them.
    """
    scenes = segment_chapter(novel_id, chapter_number, content)
    execute_query(
        "DELETE FROM narrative_evidence WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    execute_query(
        "DELETE FROM narrative_scenes WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    clear_chapter_events(novel_id, chapter_number)

    evidence_count = 0
    entities = {}
    for scene in scenes:
        char_entities = register_existing_characters(novel_id, chapter_number, scene.content)
        detected_entities = register_detected_entities(novel_id, chapter_number, scene.content)
        participant_ids = [entity.id for entity in char_entities]
        scene.participant_entity_ids = participant_ids
        for entity in char_entities + detected_entities:
            entities[entity.id] = entity
        _save_scene(scene)
        _save_evidence(_scene_to_evidence(scene))
        evidence_count += 1

    events = extract_events_for_chapter(novel_id, chapter_number)
    event_count = save_events(events)
    projection_count = update_projections_from_events(events)

    logger.info(
        "Narrative indexed chapter %s/%s: %s scenes, %s evidence spans, %s entities, %s events, %s projections",
        novel_id,
        chapter_number,
        len(scenes),
        evidence_count,
        len(entities),
        event_count,
        projection_count,
    )
    return ChapterEvidenceIndexResult(
        novel_id=novel_id,
        chapter_number=chapter_number,
        scenes_indexed=len(scenes),
        evidence_indexed=evidence_count,
        entities_touched=len(entities),
        events_indexed=event_count,
        projections_updated=projection_count,
    )
