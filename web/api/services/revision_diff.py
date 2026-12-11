from __future__ import annotations
import difflib
from typing import Any

def build_revision_diff(*, before: str, after: str, quality_before: float|None=None, quality_after: float|None=None, dimensions: list[str]|None=None) -> dict[str, Any]:
    before_lines=(before or "").splitlines(); after_lines=(after or "").splitlines()
    diff=list(difflib.unified_diff(before_lines,after_lines,fromfile="before",tofile="after",lineterm=""))
    added=sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed=sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    return {"added_words":sum(len(line[1:].split()) for line in diff if line.startswith("+") and not line.startswith("+++")),"removed_words":sum(len(line[1:].split()) for line in diff if line.startswith("-") and not line.startswith("---")),"changed_paragraphs":max(added,removed),"quality_before":quality_before,"quality_after":quality_after,"dimensions":dimensions or [],"diff_lines":diff[:400]}