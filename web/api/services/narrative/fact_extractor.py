"""Deterministic Phase B event extraction from indexed evidence."""

from __future__ import annotations

import json

from web.database import fetch_all

from .entity_registry import upsert_entity
from .event_store import make_event

ACQUIRE_KEYWORDS = ("获得", "得到", "取出", "拿到", "收起", "入手", "拾起", "夺得")
HOOK_KEYWORDS = ("神秘", "未知", "似乎", "仿佛", "暗藏", "隐约", "另有隐情", "意味深长", "秘密", "谜")


def _load_scene_entities(novel_id: str, scene_id: str) -> list[dict]:
    scene = next(
        iter(fetch_all("SELECT participant_entity_ids FROM narrative_scenes WHERE novel_id = ? AND id = ?", (novel_id, scene_id))),
        None,
    )
    if not scene:
        return []
    try:
        ids = json.loads(scene.get("participant_entity_ids") or "[]")
    except (json.JSONDecodeError, TypeError):
        ids = []
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    return fetch_all(
        f"SELECT * FROM narrative_entities WHERE novel_id = ? AND id IN ({placeholders})",
        (novel_id, *ids),
    )


def _load_item_entities(novel_id: str, text: str) -> list[dict]:
    rows = fetch_all(
        "SELECT * FROM narrative_entities WHERE novel_id = ? AND entity_type = 'item'",
        (novel_id,),
    )
    return [row for row in rows if row.get("canonical_name") and row["canonical_name"] in text]


def extract_events_for_chapter(novel_id: str, chapter_number: int) -> list:
    evidence_rows = fetch_all(
        """SELECT e.*, s.participant_entity_ids
           FROM narrative_evidence e
           JOIN narrative_scenes s ON s.id = e.scene_id
           WHERE e.novel_id = ? AND e.chapter_number = ?
           ORDER BY s.scene_index""",
        (novel_id, chapter_number),
    )
    events = []

    for evidence in evidence_rows:
        text = evidence.get("evidence_text") or ""
        scene_id = evidence.get("scene_id") or ""
        evidence_id = evidence.get("id") or ""

        for entity in _load_scene_entities(novel_id, scene_id):
            events.append(
                make_event(
                    novel_id=novel_id,
                    chapter_number=chapter_number,
                    scene_id=scene_id,
                    event_type="CHARACTER_APPEARS",
                    subject_entity_id=entity["id"],
                    payload={"name": entity.get("canonical_name", "")},
                    evidence_id=evidence_id,
                    confidence=1.0,
                )
            )

        if any(keyword in text for keyword in ACQUIRE_KEYWORDS):
            for item in _load_item_entities(novel_id, text):
                events.append(
                    make_event(
                        novel_id=novel_id,
                        chapter_number=chapter_number,
                        scene_id=scene_id,
                        event_type="ITEM_ACQUIRED",
                        subject_entity_id=item["id"],
                        payload={"item": item.get("canonical_name", "")},
                        evidence_id=evidence_id,
                        confidence=0.65,
                    )
                )

        if any(keyword in text for keyword in HOOK_KEYWORDS):
            hook_name = text.strip()[:40] or f"hook_ch{chapter_number}"
            hook = upsert_entity(
                novel_id,
                "hook",
                hook_name,
                first_seen_chapter=chapter_number,
                metadata={"source": "phase_b_heuristic", "evidence_id": evidence_id},
            )
            events.append(
                make_event(
                    novel_id=novel_id,
                    chapter_number=chapter_number,
                    scene_id=scene_id,
                    event_type="HOOK_PLANTED",
                    subject_entity_id=hook.id,
                    payload={"excerpt": hook_name},
                    evidence_id=evidence_id,
                    confidence=0.55,
                )
            )

    return events
