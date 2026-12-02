from .smash_cut_engine import markdown_report
def render_markdown(report): return markdown_report(report)
def render_json(report):
 import json
 return json.dumps(report,indent=2,ensure_ascii=False)+'\n'
