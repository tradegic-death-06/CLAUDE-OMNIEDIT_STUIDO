"""Annotation-driven match analysis; no video/audio decoding."""
from __future__ import annotations
import math
from .common_adapter import adapt_timeline
DIMS=("graphic","composition","action","subject","eyeline","colour","direction","conceptual","audio")
def validate_sequence(s):
 e=[]
 if not isinstance(s,dict) or not isinstance(s.get("title"),str) or not s.get("title","").strip(): e.append("title must be a non-empty string")
 shots=s.get("shots") if isinstance(s,dict) else None
 if not isinstance(shots,list) or len(shots)<2:return e+["shots must contain at least two entries"]
 ids=set();last=-math.inf
 for i,x in enumerate(shots):
  if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not x["id"].strip():e.append(f"shots[{i}] requires id");continue
  if x["id"] in ids:e.append("duplicate shot id: "+x["id"])
  ids.add(x["id"]);t=x.get("time_seconds")
  if t is not None:
   if not isinstance(t,(int,float)) or isinstance(t,bool) or not math.isfinite(t) or t<0:e.append(f'{x["id"]}.time_seconds invalid')
   elif t<last:e.append("shot timestamps must be ordered")
   else:last=t
  f=x.get("features",{})
  if not isinstance(f,dict):e.append(f'{x["id"]}.features must be object');continue
  for k in ("center","motion_vector","eyeline_vector"):
   v=f.get(k)
   if v is not None and (not isinstance(v,list) or len(v)!=2 or any(not isinstance(z,(int,float)) or isinstance(z,bool) or not math.isfinite(z) for z in v)):e.append(f'{x["id"]}.{k} must be finite pair')
  for k in ("scale","action_phase"):
   v=f.get(k)
   if v is not None and (not isinstance(v,(int,float)) or isinstance(v,bool) or not 0<=v<=1):e.append(f'{x["id"]}.{k} must be 0..1')
  for k in ("shape_tags","subject_ids","semantic_tags","audio_motifs"):
   v=f.get(k,[])
   if not isinstance(v,list) or any(not isinstance(z,str) or not z.strip() for z in v):e.append(f'{x["id"]}.{k} must be string array')
 return e
def jac(a,b):
 a,b=set(a),set(b);return len(a&b)/len(a|b) if a|b else 0
def num(a,b,t=.35):return None if a is None or b is None else max(0,1-abs(a-b)/max(t,1e-9))
def vec(a,b):
 if a is None or b is None:return None
 na,nb=math.hypot(*a),math.hypot(*b)
 if not na or not nb:return None
 return (max(-1,min(1,(a[0]*b[0]+a[1]*b[1])/(na*nb)))+1)/2
def point(a,b):return None if a is None or b is None else max(0,1-math.dist(a,b)/math.sqrt(2))
def colours(a,b):
 if not a or not b:return None
 def rgb(h):
  if not isinstance(h,str) or len(h)!=7 or h[0]!="#":raise ValueError("dominant colours must use #RRGGBB")
  try:return tuple(int(h[i:i+2],16) for i in (1,3,5))
  except ValueError:raise ValueError("dominant colours must use #RRGGBB")
 aa,bb=list(map(rgb,a)),list(map(rgb,b)); scale=math.sqrt(3*255**2)
 return max(0,1-sum(min(math.dist(x,y)/scale for y in bb) for x in aa)/len(aa))
def _dim(score,code,evidence):return {"status":"available","score":round(max(0,min(1,score)),4),"reason_code":code,"evidence":evidence}
def _unknown():return {"status":"unknown","score":None,"reason_code":"MISSING_FEATURES","evidence":"No paired annotations"}
def compare(a,b,tol=.35):
 x,y=a.get("features",{}),b.get("features",{});d={}
 for name,key,code in (("graphic","shape_tags","GRAPHIC_TAG_OVERLAP"),("subject","subject_ids","SUBJECT_ID_OVERLAP"),("conceptual","semantic_tags","ANNOTATED_CONCEPT_OVERLAP"),("audio","audio_motifs","ANNOTATED_AUDIO_MOTIF_OVERLAP")):
  p,q=x.get(key),y.get(key);d[name]=_dim(jac(p,q),code,{"left":p,"right":q}) if p and q else _unknown()
 vals=[]
 if x.get("center") is not None and y.get("center") is not None:vals.append(point(x["center"],y["center"]))
 if x.get("scale") is not None and y.get("scale") is not None:vals.append(num(x["scale"],y["scale"],tol))
 if isinstance(x.get("composition"),dict) and isinstance(y.get("composition"),dict):vals += [num(x["composition"][k],y["composition"][k],tol) for k in x["composition"].keys()&y["composition"].keys()]
 vals=[v for v in vals if v is not None];d["composition"]=_dim(sum(vals)/len(vals),"COMPOSITION_GEOMETRY","centre, scale and shared descriptors") if vals else _unknown()
 v=num(x.get("action_phase"),y.get("action_phase"),.25);d["action"]=_dim(v,"ACTION_PHASE_ALIGNMENT","normalized action phase") if v is not None else _unknown()
 v=vec(x.get("eyeline_vector"),y.get("eyeline_vector"));target=None
 if x.get("eyeline_target") and y.get("eyeline_target"):target=float(x["eyeline_target"]==y["eyeline_target"])
 vals=[z for z in (v,target) if z is not None];d["eyeline"]=_dim(sum(vals)/len(vals),"EYELINE_RELATIONSHIP","gaze vector and/or target") if vals else _unknown()
 v=colours(x.get("dominant_colours"),y.get("dominant_colours"));d["colour"]=_dim(v,"PALETTE_SIMILARITY","nearest RGB palette distance") if v is not None else _unknown()
 v=vec(x.get("motion_vector"),y.get("motion_vector"));d["direction"]=_dim(v,"MOTION_DIRECTION","normalized motion vectors; opposite = 0") if v is not None else _unknown()
 return d
def analyze_sequence(s,settings=None,profile_name="balanced"):
 s=adapt_timeline(s)
 errors=validate_sequence(s)
 if errors:raise ValueError("; ".join(errors))
 settings=settings or {};defs=settings.get("defaults",{});profiles=settings.get("profiles",{})
 if profile_name not in profiles:raise ValueError("unknown profile: "+profile_name)
 weights=profiles[profile_name].get("weights",{})
 if not weights or any(k not in DIMS or not isinstance(v,(int,float)) or isinstance(v,bool) or v<0 for k,v in weights.items()):raise ValueError("invalid profile weights")
 total=sum(weights.values());out=[]
 for a,b in zip(s["shots"],s["shots"][1:]):
  dims=compare(a,b,defs.get("numeric_tolerance",.35));usable=[(v["score"],weights.get(k,0)) for k,v in dims.items() if v["status"]=="available" and weights.get(k,0)>0];represented=sum(w for _,w in usable);score=sum(v*w for v,w in usable)/represented if represented else 0;confidence=represented/total if total else 0
  diag=[]
  def add(c,se,m):diag.append({"code":c,"severity":se,"message":m})
  if confidence<defs.get("minimum_confidence",.35):add("LOW_EVIDENCE_COVERAGE","warning","Insufficient annotated feature weight.")
  if confidence>=defs.get("minimum_confidence",.35) and score<defs.get("weak_threshold",.45):add("WEAK_MATCH","review","Available metadata shows limited correspondence.")
  if confidence>=defs.get("minimum_confidence",.35) and score>=defs.get("strong_threshold",.78):add("STRONG_MATCH","info","Metadata shows strong correspondence; verify in playback.")
  if dims["action"]["status"]=="available" and dims["action"]["score"]<.4:add("ACTION_PHASE_MISMATCH","review","Action phases differ; inspect cut timing.")
  if dims["direction"]["status"]=="available" and dims["direction"]["score"]<.15:add("DIRECTION_REVERSAL","review","Motion vectors oppose; verify axis and intent.")
  if a.get("intentional_contrast") or b.get("intentional_contrast"):add("INTENTIONAL_CONTRAST","info","Low continuity may be purposeful.")
  if any(v["status"]=="unknown" for v in dims.values()):add("MISSING_FEATURES","info","Unknown dimensions were excluded from scoring.")
  out.append({"boundary":a["id"]+" -> "+b["id"],"left_shot_id":a["id"],"right_shot_id":b["id"],"overall_score":round(score,4),"confidence":round(confidence,4),"dimensions":dims,"diagnostics":diag})
 return {"title":s["title"],"profile":profile_name,"candidate_count":len(out),"candidates":out,"limitations":["Scores use supplied annotations only; no media is decoded.","Conceptual meaning and intent require human judgement."]}
