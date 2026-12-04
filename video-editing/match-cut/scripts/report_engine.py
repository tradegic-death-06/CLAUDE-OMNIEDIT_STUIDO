"""JSON/Markdown command-line report renderer."""
import argparse,json,sys
from pathlib import Path
from .match_engine import analyze_sequence
from omniedit_common.reporting import render_json
def render_markdown(r):
 lines=[f'# {r["title"]}',"",f'Profile: **{r["profile"]}**',f'Candidates: **{r["candidate_count"]}**']
 for c in r["candidates"]:
  lines += ["",f'## {c["boundary"]}',f'- Overall: {c["overall_score"]:.3f}',f'- Confidence: {c["confidence"]:.3f}',"","| Dimension | Score | Status | Reason |","|---|---:|---|---|"]
  lines += [f'| {k} | {v["score"] if v["score"] is not None else "—"} | {v["status"]} | {v["reason_code"]} |' for k,v in c["dimensions"].items()]
  lines += ["","### Diagnostics"]+[f'- **{x["code"]}** ({x["severity"]}): {x["message"]}' for x in c["diagnostics"]]
 lines += ["","## Limits"]+["- "+x for x in r["limitations"]];return "\n".join(lines)+"\n"
def main(argv=None):
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--settings",required=True);p.add_argument("--profile",default="balanced");p.add_argument("--format",choices=["json","markdown"],default="json");p.add_argument("--output");a=p.parse_args(argv)
 try:
  s=json.loads(Path(a.input).read_text());cfg=json.loads(Path(a.settings).read_text());r=analyze_sequence(s,cfg,a.profile);txt=render_json(r) if a.format=="json" else render_markdown(r)
  if a.output:Path(a.output).write_text(txt)
  else:sys.stdout.write(txt)
  return 0
 except (OSError,ValueError,TypeError,json.JSONDecodeError) as e:print("error:",e,file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
