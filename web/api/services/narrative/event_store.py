"""Event persistence for Narrative OS Phase B."""

from __future__ import annotations

import hashlib
import json

from web.database import execute_query, fetch_all

from .contracts import NarrativeEvent


def _event_id(
    novel_id: str,
    chapter_number: int,
    scene_id: str,
    event_type: str,
    subject_entity_id: str = "",
    object_entity_id: str = "",
    target_entity_id: str = "",
    evidence_id: str = "",
) -> str:
    raw = ":".join(
        [
            novel_id,
            str(chapter_number),
            scene_id,
            event_type,
            subject_entity_id,
            object_entity_id,
            target_entity_id,
            evidence_id,
        ]
    ).encode("utf-8")
    return f"nev_{hashlib.sha1(raw).hexdigest()[:24]}"


def make_event(
    *,
    novel_id: str,
    chapter_number: int,
    scene_id: str,
    event_type: str,
    subject_entity_id: str = "",
    object_entity_id: str = "",
    target_entity_id: str = "",
    payload: dict | None = None,
    evidence_id: str = "",
    confidence: float = 1.0,
    source: str = "phase_b_heuristic",
) -> NarrativeEvent:
    return NarrativeEvent(
        id=_event_id(
            novel_id,
            chapter_number,
            scene_id,
            event_type,
            subject_entity_id,
            object_entity_id,
            target_entity_id,
            evidence_id,
        ),
        novel_id=novel_id,
        chapter_number=chapter_number,
        scene_id=scene_id,
        event_type=event_type,
        subject_entity_id=subject_entity_id,
        object_entity_id=object_entity_id,
        target_entity_id=target_entity_id,
        payload=payload or {},
        evidence_id=evidence_id,
        confidence=confidence,
        source=source,
    )


def clear_chapter_events(novel_id: str, chapter_number: int) -> None:
    execute_query(
        "DELETE FROM narrative_events WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )


def save_events(events: list[NarrativeEvent]) -> int:
    count = 0
    for event in events:
        execute_query(
            """INSERT OR REPLACE INTO narrative_events
               (id, novel_id, chapter_number, scene_id, event_type, subject_entity_id,
                object_entity_id, target_entity_id, event_time_label, payload,
                evidence_id, confidence, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event.id,
                event.novel_id,
                event.chapter_number,
                event.scene_id,
                event.event_type,
                event.subject_entity_id,
                event.object_entity_id,
                event.target_entity_id,
                event.event_time_label,
                json.dumps(event.payload, ensure_ascii=False, sort_keys=True),
                event.evidence_id,
                event.confidence,
                event.source,
            ),
        )
        count += 1
    return count


def list_events_for_chapter(novel_id: str, chapter_number: int) -> list[dict]:
    return fetch_all(
        """SELECT * FROM narrative_events
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY created_at, id""",
        (novel_id, chapter_number),
    )


def list_events(
    novel_id: str,
    *,
    start_chapter: int | None = None,
    end_chapter: int | None = None,
) -> list[dict]:
    clauses = ["novel_id = ?"]
    params: list = [novel_id]
    if start_chapter is not None:
        clauses.append("chapter_number >= ?")
        params.append(start_chapter)
    if end_chapter is not None:
        clauses.append("chapter_number <= ?")
        params.append(end_chapter)
    where = " AND ".join(clauses)
    return fetch_all(
        f"""SELECT * FROM narrative_events
            WHERE {where}
            ORDER BY chapter_number, created_at, id""",
        tuple(params),
    )


def row_to_event(row: dict) -> NarrativeEvent:
    try:
        payload = json.loads(row.get("payload") or "{}")
    except (json.JSONDecodeError, TypeError):
        payload = {}
    return NarrativeEvent(
        id=row.get("id", ""),
        novel_id=row.get("novel_id", ""),
        chapter_number=int(row.get("chapter_number") or 0),
        scene_id=row.get("scene_id") or "",
        event_type=row.get("event_type") or "",
        subject_entity_id=row.get("subject_entity_id") or "",
        object_entity_id=row.get("object_entity_id") or "",
        target_entity_id=row.get("target_entity_id") or "",
        event_time_label=row.get("event_time_label") or "",
        payload=payload,
        evidence_id=row.get("evidence_id") or "",
        confidence=float(row.get("confidence") or 0),
        source=row.get("source") or "",
    )
