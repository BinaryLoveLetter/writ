"""Public indexing entrypoints for Narrative OS Phase A."""

from __future__ import annotations

import logging
import os

from .contracts import ChapterEvidenceIndexResult
from .evidence_store import index_chapter_evidence

logger = logging.getLogger(__name__)


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


def narrative_os_enabled() -> bool:
    return _env_value("NARRATIVE_OS_ENABLED", "true").lower() not in {"0", "false", "no", "off"}


def index_saved_chapter(novel_id: str, chapter_number: int, content: str) -> ChapterEvidenceIndexResult | None:
    if not narrative_os_enabled():
        return None
    try:
        return index_chapter_evidence(novel_id, chapter_number, content)
    except Exception as exc:
        logger.warning("Narrative Phase A indexing skipped after failure: %s", exc, exc_info=True)
        return None
