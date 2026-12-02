"""Explainable smash-cut analysis over annotated shot metadata."""
import argparse,json,math
from pathlib import Path
EMOTIONS={'anger','fear','joy','sadness','surprise','disgust','calm','tension','humour','absurdity','seriousness','neutral'}
class InputError(ValueError): pass

def num(v,name,lo=None,hi=None):
 if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v): raise InputError(f'{name} must be a finite number')
 v=float(v)
 if lo is not None and v<lo: raise InputError(f'{name} must be >= {lo}')
 if hi is not None and v>hi: raise InputError(f'{name} must be <= {hi}')
 return v

def validate(data):
 if not isinstance(data,dict) or not isinstance(data.get('shots'),list) or len(data['shots'])<2: raise InputError('input requires at least two shots')
 out=[]; ids=set(); prev=0.
 for i,r in enumerate(data['shots']):
  if not isinstance(r,dict): raise InputError(f'shots[{i}] must be an object')
  sid=r.get('id')
  if not isinstance(sid,str) or not sid.strip() or sid in ids: raise InputError(f'shots[{i}].id must be unique non-empty text')
  ids.add(sid); start=num(r.get('start'),sid+'.start',0); end=num(r.get('end'),sid+'.end',0)
  if end<=start: raise InputError(f'{sid}: end must exceed start')
  if i and start<prev: raise InputError('shots must be chronological and non-overlapping')
  s=dict(r); s.update(start=start,end=end,duration=end-start)
  for k in ('energy','brightness','visual_density','loudness_db'):
   if k in s: s[k]=num(s[k],sid+'.'+k,None if k=='loudness_db' else 0)
  for k in ('mood','tone','context','shot_scale','framing','colour','composition','sound_state','narrative_function'):
   if k in s and not isinstance(s[k],str): raise InputError(f'{sid}.{k} must be text')
  if 'emotion' in s and s['emotion'] not in EMOTIONS: raise InputError(f'{sid}.emotion is unsupported')
  if 'annotation_confidence' in s: s['annotation_confidence']=num(s['annotation_confidence'],sid+'.annotation_confidence',0,1)
  prev=end; out.append(s)
 return out

def contrast(a,b,fields):
 hits=[k for k in fields if a.get(k) and b.get(k) and str(a[k]).casefold()!=str(b[k]).casefold()]
 return min(1,len(hits)/len(fields)),hits

def analyze_transition(a,b,profile=None):
 p=profile or {}; w=p.get('weights',{'tonal':.18,'audio':.18,'visual':.16,'pacing':.14,'emotion':.18,'narrative':.16})
 if not isinstance(w,dict) or not w or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in w.values()) or sum(w.values())<=0: raise InputError('weights must be finite, non-negative, and sum to > 0')
 tonal,th=contrast(a,b,('mood','tone','context')); visual,vh=contrast(a,b,('shot_scale','framing','colour','composition'))
 audio=0.; reasons=[]; sa=a.get('sound_state'); sb=b.get('sound_state')
 if sa and sb and sa.casefold()!=sb.casefold(): audio=.65; reasons.append('sound_state_change')
 if 'loudness_db' in a and 'loudness_db' in b:
  delta=abs(b['loudness_db']-a['loudness_db']); audio=max(audio,min(1,delta/24))
  if delta>=12: reasons.append('large_loudness_delta')
 if sa and sa.casefold() in ('silence','silent') and sb and sb.casefold() not in ('silence','silent'): reasons.append('silence_to_sound')
 if sb and sb.casefold() in ('silence','silent') and sa and sa.casefold() not in ('silence','silent'): reasons.append('sound_to_silence')
 energy=abs(b.get('energy',0)-a.get('energy',0)) if 'energy' in a and 'energy' in b else 0
 pacing=max(min(1,abs(b['duration']-a['duration'])/max(a['duration'],b['duration'])),min(1,energy/10))
 emotion=float(bool(a.get('emotion') and b.get('emotion') and a['emotion']!=b['emotion']))
 narrative=float(bool(a.get('narrative_function') and b.get('narrative_function') and a['narrative_function'].casefold()!=b['narrative_function'].casefold()))
 parts={'tonal':tonal,'audio':audio,'visual':visual,'pacing':pacing,'emotion':emotion,'narrative':narrative}
 score=round(max(0,min(100,100*sum(parts.get(k,0)*v for k,v in w.items())/sum(w.values()))),2)
 threshold=num(p.get('smash_cut_threshold',55),'smash_cut_threshold',0,100)
 count=sum(k in s for s in (a,b) for k in ('mood','tone','context','emotion','energy','sound_state','shot_scale','framing','colour','composition','narrative_function'))
 confidence=round(min(1,count/22)*min(a.get('annotation_confidence',1),b.get('annotation_confidence',1)),3)
 reasons += ['tonal_'+x+'_change' for x in th]+['visual_'+x+'_change' for x in vh]
 if emotion: reasons.append('emotional_state_change')
 if narrative: reasons.append('narrative_function_change')
 if pacing>=.5: reasons.append('strong_duration_contrast')
 if score>=threshold and not reasons: reasons.append('combined_editorial_contrast')
 verdict='strong_candidate' if score>=threshold else 'moderate_candidate' if score>=threshold*.65 else 'weak_candidate'
 if confidence<.25 and score>=threshold: verdict='insufficient_annotation'
 return {'from_shot':a['id'],'to_shot':b['id'],'cut_time':round(a['end'],3),'score':score,'confidence':confidence,'verdict':verdict,'components':{k:round(v,3) for k,v in parts.items()},'reasons':reasons,'contrast_fields':{'tonal':th,'visual':vh},'audio_loudness_delta_db':round(abs(b['loudness_db']-a['loudness_db']),2) if 'loudness_db' in a and 'loudness_db' in b else None}

def analyze(data,profile=None):
 shots=validate(data); ts=[analyze_transition(a,b,profile) for a,b in zip(shots,shots[1:])]
 return {'schema_version':'1.0','project':data.get('project','Untitled'),'shot_count':len(shots),'transition_count':len(ts),'summary':{'strong_candidates':sum(t['verdict']=='strong_candidate' for t in ts),'moderate_candidates':sum(t['verdict']=='moderate_candidate' for t in ts),'weak_candidates':sum(t['verdict']=='weak_candidate' for t in ts),'mean_score':round(sum(t['score'] for t in ts)/len(ts),2)},'transitions':ts,'limitations':['Analysis uses supplied annotations; it does not inspect source video or audio.','Scores estimate contrast, not guaranteed audience response or artistic quality.','Human review is required for motivation, comprehension, performance, and final timing.']}

def markdown_report(r):
 lines=[f"# Smash-cut analysis: {r['project']}",'',f"Shots: {r['shot_count']} | Transitions: {r['transition_count']}",'','## Summary',f"- Strong candidates: {r['summary']['strong_candidates']}",f"- Moderate candidates: {r['summary']['moderate_candidates']}",f"- Weak candidates: {r['summary']['weak_candidates']}",f"- Mean contrast score: {r['summary']['mean_score']}/100",'','## Transition diagnostics']
 for t in r['transitions']: lines += [f"### {t['from_shot']} → {t['to_shot']} at {t['cut_time']:.3f}s",f"- Verdict: {t['verdict']} | Score: {t['score']}/100 | Confidence: {t['confidence']}",f"- Reasons: {', '.join(t['reasons']) or 'No strong contrast signal'}",'']
 lines+=['## Limitations']+['- '+x for x in r['limitations']]
 return '\n'.join(lines)+'\n'

def main(argv=None):
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('input',type=Path); ap.add_argument('--profile',type=Path); ap.add_argument('--format',choices=('json','markdown'),default='json'); ap.add_argument('--output',type=Path); args=ap.parse_args(argv)
 try:
  d=json.loads(args.input.read_text()); p=json.loads(args.profile.read_text()) if args.profile else None; r=analyze(d,p); out=json.dumps(r,indent=2)+'\n' if args.format=='json' else markdown_report(r)
  if args.output: args.output.write_text(out)
  else: print(out,end='')
  return 0
 except (OSError,json.JSONDecodeError,InputError) as e: ap.exit(2,f'error: {e}\n')
if __name__=='__main__': raise SystemExit(main())
