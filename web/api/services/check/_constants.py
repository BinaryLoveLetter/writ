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

ACTION_STATUS_MAP = {
    "run_missing_self_checks": {"missing"},
    "rerun_invalid_self_checks": {"invalid"},
    "revise_low_score_chapters": {"low_score"},
    "all": {"missing", "invalid", "low_score"},
}

EXECUTABLE_QUEUE_STATUSES = {"missing", "invalid"}
MAX_EXECUTION_LIMIT = 10
REVISION_DRAFT_MAX_CHARS = 24000
MAX_REVISION_BATCH_LIMIT = 5
DEFAULT_REVISION_BATCH_LIMIT = 3
REVISION_BATCH_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
REVISION_BATCH_ACTIVE_STATUSES = {"pending", "running", "cancel_requested"}
REVISION_BATCH_ACTIONABLE_STATUSES = REVISION_BATCH_ACTIVE_STATUSES | {"completed_with_issues", "failed"}
REVISION_BATCH_STALE_AFTER_SECONDS = 300
REVISION_BATCH_LEASE_SECONDS = 120

SECRET_PATTERNS = [
    re.compile(r"sk-(?:cp|ant|proj)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]
