"""Metadata-only chapter self-check remediation plan."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

from llm_client import LLMClient
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one, get_connection


from ._constants import *
from ._utils import _utc_now, _utc_after, _parse_timestamp

def acquire_revision_batch_lease(
    batch_id: str,
    *,
    lease_owner: str,
    ttl_seconds: int = REVISION_BATCH_LEASE_SECONDS,
) -> bool:
    """Claim a batch lease so only one worker process runs it at a time."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    now = _utc_now()
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_owner = ?, lease_expires_at = ?
           WHERE id = ?
             AND status NOT IN ('completed', 'completed_with_issues', 'failed', 'cancelled')
             AND (
               lease_owner = ''
               OR lease_owner = ?
               OR lease_expires_at = ''
               OR lease_expires_at IS NULL
               OR lease_expires_at <= ?
             )""",
        (lease_owner, _utc_after(ttl_seconds), batch_id, lease_owner, now),
    )
    conn.commit()
    return cursor.rowcount == 1

def refresh_revision_batch_lease(
    batch_id: str,
    *,
    lease_owner: str,
    ttl_seconds: int = REVISION_BATCH_LEASE_SECONDS,
) -> bool:
    """Extend an existing batch lease owned by this worker."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_expires_at = ?
           WHERE id = ? AND lease_owner = ?""",
        (_utc_after(ttl_seconds), batch_id, lease_owner),
    )
    conn.commit()
    return cursor.rowcount == 1

def release_revision_batch_lease(batch_id: str, *, lease_owner: str) -> bool:
    """Release a batch lease owned by this worker."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_owner = '', lease_expires_at = ''
           WHERE id = ? AND lease_owner = ?""",
        (batch_id, lease_owner),
    )
    conn.commit()
    return cursor.rowcount == 1
