"""Deterministic JSON and Markdown report rendering."""
import json
from dataclasses import asdict,is_dataclass

def _data(report):
    value=report.to_dict() if hasattr(report,"to_dict") else asdict(report) if is_dataclass(report) else report
    if not isinstance(value,dict): raise ValueError("Report must serialize to an object")
    return value

def render_json(report,indent=2): return json.dumps(_data(report),indent=indent,ensure_ascii=False,sort_keys=True)+"\\n"

def render_markdown(report):
    data=_data(report); lines=[f"# {data.get('title','Analysis report')}","","## Findings",""]
    findings=data.get("findings") or []
    if not findings: lines.append("No findings recorded.")
    for item in findings: lines.append(f"- **{str(item.get('severity','info')).upper()} — {item.get('code','NOTE')}:** {item.get('message','')}")
    scores=data.get("scores") or {}
    if scores: lines.extend(["","## Scores",""]+[f"- **{k}:** {v if v is not None else 'unknown'}" for k,v in sorted(scores.items())])
    for heading,key in (("Warnings","warnings"),("Limitations","limitations")):
        values=data.get(key) or []; lines.extend(["",f"## {heading}",""]+[f"- {x}" for x in values] if values else ["",f"## {heading}","","- None recorded."])
    return "\\n".join(lines).rstrip()+"\\n"
