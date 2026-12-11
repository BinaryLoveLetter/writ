from __future__ import annotations
import json
from typing import Any
from web.database import execute_query, fetch_one
DIMENSIONS=("logic","character","continuity","timeline","pacing","opening_ending","style","publish_compliance")
def _s(v,f):
    try:return max(0.0,min(100.0,float(v)))
    except:return f
def build_quality_dimensions(quality:Any,chapter_data:dict[str,Any])->list[dict[str,Any]]:
    q=quality or {}; get=(q.get if isinstance(q,dict) else lambda k,d=None:getattr(q,k,d))
    text=json.dumps(get("detailed_issues",[]) or [],ensure_ascii=False).lower()
    pub=(chapter_data.get("publish_compliance") or {}).get("status","")
    vals={"logic":75.0,"character":_s(get("consistency_score",75),75),"continuity":_s(get("coherence_score",75),75),"timeline":55.0 if "timeline" in text else _s(get("coherence_score",75),75),"pacing":_s((get("readability") or {}).get("readability_score",75),75),"opening_ending":75.0,"style":_s(get("ai_score",75),75),"publish_compliance":100.0 if pub=="PASS" else 55.0 if pub=="REVIEW" else 20.0}
    return [{"dimension_key":k,"score":round(v,1),"status":"warning" if v<70 else "pass","issue_count":text.count(k),"summary":""} for k,v in vals.items()]
def save_quality_report(*,novel_id:str,chapter_id:str|None,chapter_number:int,artifact_id:str|None,quality:Any,chapter_data:dict[str,Any])->dict[str,Any]:
    dims=build_quality_dimensions(quality,chapter_data); overall=_s(getattr(quality,"overall_score",None) or (quality or {}).get("overall_score",0),0)
    payload={"quality_report":{"overall_score":overall,"dimensions":dims}}
    if artifact_id:
        try:
            row=fetch_one("SELECT source_refs_json FROM chapter_artifacts WHERE id=?",(artifact_id,))
            src=json.loads(row["source_refs_json"] or "{}") if row else {}
            src.update(payload)
            execute_query("UPDATE chapter_artifacts SET source_refs_json=? WHERE id=?",(json.dumps(src,ensure_ascii=False),artifact_id))
        except Exception:
            pass
    return {"report_id":artifact_id or "memory","overall_score":overall,"dimensions":dims}

def get_latest_quality_report(novel_id:str,chapter_number:int)->dict[str,Any]|None:
    try:
        row=fetch_one("SELECT source_refs_json FROM chapter_artifacts WHERE novel_id=? AND chapter_number=? ORDER BY created_at DESC LIMIT 1",(novel_id,int(chapter_number)))
    except Exception:
        return None
    return json.loads(row["source_refs_json"] or "{}").get("quality_report") if row else None