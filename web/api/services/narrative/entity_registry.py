"""Entity registry for Narrative OS Phase A."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Iterable

from web.database import execute_query, fetch_all, fetch_one

from .contracts import NarrativeEntity


ENTITY_NAME_RE = re.compile(r"[\u4e00-\u9fffA-Za-z][\u4e00-\u9fffA-Za-z0-9·]{1,23}")
LOCATION_HINTS = ("城", "镇", "村", "山", "湖", "江", "河", "谷", "宗", "门", "殿", "楼", "阁", "院", "宫")
ITEM_HINTS = ("剑", "刀", "令", "符", "印", "珠", "玉", "书", "灯", "镜", "丹", "甲", "舟")


def _entity_id(novel_id: str, entity_type: str, canonical_name: str) -> str:
    raw = f"{novel_id}:{entity_type}:{canonical_name}".encode("utf-8")
    return f"ne_{hashlib.sha1(raw).hexdigest()[:24]}"


def _json_dump(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _guess_entity_type(name: str) -> str:
    if any(name.endswith(hint) for hint in LOCATION_HINTS):
        return "location"
    if any(hint in name for hint in ITEM_HINTS) and len(name) <= 8:
        return "item"
    return "term"


def _candidate_names(text: str, limit: int = 40) -> list[str]:
    names: list[str] = []
    seen = set()
    for match in ENTITY_NAME_RE.finditer(text or ""):
        name = match.group(0).strip("，。！？、；：,.!?;:（）()《》“”\"'")
        if len(name) < 2 or name.isdigit() or name in seen:
            continue
        if len(name) > 24:
            continue
        seen.add(name)
        names.append(name)
        if len(names) >= limit:
            break
    return names


def upsert_entity(
    novel_id: str,
    entity_type: str,
    canonical_name: str,
    *,
    first_seen_chapter: int = 0,
    aliases: Iterable[str] | None = None,
    metadata: dict | None = None,
) -> NarrativeEntity:
    canonical_name = (canonical_name or "").strip()
    if not canonical_name:
        raise ValueError("canonical_name is required")

    existing = fetch_one(
        """SELECT * FROM narrative_entities
           WHERE novel_id = ? AND entity_type = ? AND canonical_name = ?""",
        (novel_id, entity_type, canonical_name),
    )
    entity_id = existing["id"] if existing else _entity_id(novel_id, entity_type, canonical_name)
    alias_list = list(dict.fromkeys(aliases or []))
    meta = metadata or {}

    if existing:
        old_aliases = json.loads(existing.get("aliases") or "[]")
        merged_aliases = list(dict.fromkeys(old_aliases + alias_list))
        old_first_seen = int(existing.get("first_seen_chapter") or 0)
        new_first_seen = old_first_seen
        if first_seen_chapter and (not old_first_seen or first_seen_chapter < old_first_seen):
            new_first_seen = first_seen_chapter
        execute_query(
            """UPDATE narrative_entities
               SET aliases = ?, first_seen_chapter = ?, metadata = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            ( _json_dump(merged_aliases), new_first_seen, _json_dump(meta), entity_id),
        )
        return NarrativeEntity(
            id=entity_id,
            novel_id=novel_id,
            entity_type=entity_type,
            canonical_name=canonical_name,
            aliases=merged_aliases,
            first_seen_chapter=new_first_seen,
            status=existing.get("status") or "active",
            metadata=meta,
        )

    execute_query(
        """INSERT INTO narrative_entities
           (id, novel_id, entity_type, canonical_name, aliases, first_seen_chapter, metadata)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (entity_id, novel_id, entity_type, canonical_name, _json_dump(alias_list), first_seen_chapter, _json_dump(meta)),
    )
    return NarrativeEntity(
        id=entity_id,
        novel_id=novel_id,
        entity_type=entity_type,
        canonical_name=canonical_name,
        aliases=alias_list,
        first_seen_chapter=first_seen_chapter,
        metadata=meta,
    )


def register_existing_characters(novel_id: str, chapter_number: int, text: str) -> list[NarrativeEntity]:
    characters = fetch_all(
        "SELECT name, role, status FROM characters WHERE novel_id = ?",
        (novel_id,),
    )
    touched: list[NarrativeEntity] = []
    for character in characters:
        name = character.get("name") or ""
        if name and name in text:
            touched.append(
                upsert_entity(
                    novel_id,
                    "character",
                    name,
                    first_seen_chapter=chapter_number,
                    metadata={"role": character.get("role") or "", "status": character.get("status") or ""},
                )
            )
    return touched


def register_detected_entities(novel_id: str, chapter_number: int, text: str, limit: int = 30) -> list[NarrativeEntity]:
    touched: list[NarrativeEntity] = []
    for name in _candidate_names(text, limit=limit):
        touched.append(
            upsert_entity(
                novel_id,
                _guess_entity_type(name),
                name,
                first_seen_chapter=chapter_number,
                metadata={"source": "phase_a_heuristic"},
            )
        )
    return touched
