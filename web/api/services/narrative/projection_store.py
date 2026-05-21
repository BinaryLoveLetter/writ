"""State projections for Narrative OS Phase B."""

from __future__ import annotations

import hashlib
import json

from web.database import execute_query

from .contracts import NarrativeEvent, NarrativeProjection


def _projection_id(novel_id: str, projection_type: str, entity_id: str) -> str:
    raw = f"{novel_id}:{projection_type}:{entity_id}".encode("utf-8")
    return f"npr_{hashlib.sha1(raw).hexdigest()[:24]}"


def _save_projection(projection: NarrativeProjection) -> None:
    execute_query(
        """INSERT OR REPLACE INTO narrative_projections
           (id, novel_id, projection_type, entity_id, chapter_number, state_json, source_event_ids, built_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (
            projection.id,
            projection.novel_id,
            projection.projection_type,
            projection.entity_id,
            projection.chapter_number,
            json.dumps(projection.state_json, ensure_ascii=False, sort_keys=True),
            json.dumps(projection.source_event_ids, ensure_ascii=False),
        ),
    )


def update_projections_from_events(events: list[NarrativeEvent]) -> int:
    updated = 0
    for event in events:
        if event.event_type == "CHARACTER_APPEARS" and event.subject_entity_id:
            _save_projection(
                NarrativeProjection(
                    id=_projection_id(event.novel_id, "character_presence", event.subject_entity_id),
                    novel_id=event.novel_id,
                    projection_type="character_presence",
                    entity_id=event.subject_entity_id,
                    chapter_number=event.chapter_number,
                    state_json={
                        "last_seen_chapter": event.chapter_number,
                        "last_scene_id": event.scene_id,
                        "evidence_id": event.evidence_id,
                    },
                    source_event_ids=[event.id],
                )
            )
            updated += 1
        elif event.event_type == "ITEM_ACQUIRED" and event.subject_entity_id:
            _save_projection(
                NarrativeProjection(
                    id=_projection_id(event.novel_id, "item_state", event.subject_entity_id),
                    novel_id=event.novel_id,
                    projection_type="item_state",
                    entity_id=event.subject_entity_id,
                    chapter_number=event.chapter_number,
                    state_json={
                        "status": "mentioned_or_acquired",
                        "last_seen_chapter": event.chapter_number,
                        "last_scene_id": event.scene_id,
                        "evidence_id": event.evidence_id,
                    },
                    source_event_ids=[event.id],
                )
            )
            updated += 1
        elif event.event_type == "HOOK_PLANTED" and event.subject_entity_id:
            _save_projection(
                NarrativeProjection(
                    id=_projection_id(event.novel_id, "hook_state", event.subject_entity_id),
                    novel_id=event.novel_id,
                    projection_type="hook_state",
                    entity_id=event.subject_entity_id,
                    chapter_number=event.chapter_number,
                    state_json={
                        "status": "planted",
                        "planted_chapter": event.chapter_number,
                        "last_scene_id": event.scene_id,
                        "evidence_id": event.evidence_id,
                    },
                    source_event_ids=[event.id],
                )
            )
            updated += 1
    return updated
