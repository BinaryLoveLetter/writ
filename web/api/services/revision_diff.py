from __future__ import annotations
import difflib
from typing import Any

def build_revision_diff(*, before: str, after: str, quality_before: float|None=None, quality_after: float|None=None, dimensions: list[str]|None=None) -> dict[str, Any]:
    before_lines=(before or "").splitlines(); after_lines=(after or "").splitlines()
    diff=list(difflib.unified_diff(before_lines,after_lines,fromfile="before",tofile="after",lineterm=""))
    added=sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed=sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    return {"added_words":sum(len(line[1:].split()) for line in diff if line.startswith("+") and not line.startswith("+++")),"removed_words":sum(len(line[1:].split()) for line in diff if line.startswith("-") and not line.startswith("---")),"changed_paragraphs":max(added,removed),"quality_before":quality_before,"quality_after":quality_after,"dimensions":dimensions or [],"diff_lines":diff[:400]}
def preview_revisions(items: list[dict], *, status: str = "preview_ready") -> dict:
    rows=[]
    for item in items:
        rows.append({"chapter_number":item.get("chapter_number"),"title":item.get("title",""),"status":"preview_ready","diff":build_revision_diff(before=item.get("before_content",""),after=item.get("after_content",""),quality_before=item.get("quality_before"),quality_after=item.get("quality_after"),dimensions=item.get("dimensions"))})
    return {"status":status,"total_items":len(rows),"items":rows}
def build_apply_plan(preview: dict, *, confirm_apply: bool = False) -> dict:
    if not confirm_apply:
        raise ValueError("应用修订必须显式确认")
    items=preview.get("items") or []
    return {"status":"approved" if items else "empty","total_items":len(items),"apply_policy":"manual","chapter_numbers":[item.get("chapter_number") for item in items]}