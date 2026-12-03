#!/usr/bin/env python3
"""Run shared foundation tests and each skill's pytest suite."""
import os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; SKILL_ROOT=ROOT/"video-editing"
def run(label,cwd,path):
 print(f"\n===== {label} =====",flush=True); env=os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"]="1"
 common=str(ROOT/"common"/"src"); env["PYTHONPATH"]=common+(os.pathsep+env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
 return subprocess.run([sys.executable,"-m","pytest","-q","-p","no:cacheprovider",path],cwd=cwd,env=env).returncode
def main():
 results=[("common",run("COMMON FOUNDATION",ROOT,"common/tests"))]
 skills=sorted(p.parent for p in SKILL_ROOT.glob("*/SKILL.md"))
 if not skills: print("No skills found",file=sys.stderr); return 2
 for p in skills:
  if not (p/"tests").is_dir(): results.append((p.name,2)); continue
  results.append((p.name,run(str(p.relative_to(ROOT)),p,"tests")))
 print("\n===== TEST SUMMARY =====")
 for n,c in results: print(f"{'PASS' if c==0 else 'FAIL'} {n}")
 failed=[n for n,c in results if c]
 if failed: print("Failed: "+", ".join(failed),file=sys.stderr); return 1
 print(f"All {len(results)} suites passed."); return 0
if __name__=="__main__": raise SystemExit(main())
