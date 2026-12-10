"""Replay utilities for rebuilding Narrative OS projections."""

from __future__ import annotations

from pydantic import BaseModel

from web.database import execute_query

from .event_store import list_events, row_to_event
from .projection_store import update_projections_from_events


class ProjectionReplayResult(BaseModel):
    novel_id: str
    start_chapter: int | None = None
    end_chapter: int | None = None
    events_replayed: int = 0
    projections_rebuilt: int = 0


def clear_projections(
    novel_id: str,
    *,
    projection_types: list[str] | None = None,
) -> None:
    if projection_types:
        placeholders = ",".join("?" for _ in projection_types)
        execute_query(
            f"DELETE FROM narrative_projections WHERE novel_id = ? AND projection_type IN ({placeholders})",
            (novel_id, *projection_types),
        )
        return
    execute_query("DELETE FROM narrative_projections WHERE novel_id = ?", (novel_id,))


def rebuild_projections(
    novel_id: str,
    *,
    start_chapter: int | None = None,
    end_chapter: int | None = None,
    projection_types: list[str] | None = None,
) -> ProjectionReplayResult:
    """Rebuild latest-state projections from stored events.

    The first implementation rebuilds the current supported projection types.
    Range parameters limit the source event stream, which is useful for tests
    and local repair jobs. Full production repair should normally rebuild the
    entire novel so latest-state projections are coherent.
    """
    clear_projections(novel_id, projection_types=projection_types)
    rows = list_events(novel_id, start_chapter=start_chapter, end_chapter=end_chapter)
    events = [row_to_event(row) for row in rows]
    rebuilt = update_projections_from_events(events)
    return ProjectionReplayResult(
        novel_id=novel_id,
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        events_replayed=len(events),
        projections_rebuilt=rebuilt,
    )
