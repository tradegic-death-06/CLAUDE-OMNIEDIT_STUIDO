"""Explainable smash-cut analysis over human-annotated shot metadata."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from typing import Any
from .common_adapter import adapt_timeline
EMOTIONS={'anger','fear','joy','sadness','surprise','disgust','calm','tension','humour','absurdity','seriousness','neutral'}
WEIGHT_KEYS={'tonal','audio','visual','pacing','emotion','narrative'}
DEFAULT_PROFILE={'smash_cut_threshold':55,'weights':{'tonal':.18,'audio':.18,'visual':.16,'pacing':.14,'emotion':.18,'narrative':.16},'timing_offsets':[-.5,-.25,0,.25,.5]}
SILENCE={'silence','silent','none','muted'}
class InputError(ValueError):
    """Raised when input metadata or a scoring profile is invalid."""
def num(value:Any,name:str,lo=None,hi=None)->float:
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value): raise InputError(f'{name} must be a finite number')
    value=float(value)
    if lo is not None and value<lo: raise InputError(f'{name} must be >= {lo}')
    if hi is not None and value>hi: raise InputError(f'{name} must be <= {hi}')
    return value
def validate(data:Any)->list[dict]:
    if not isinstance(data,dict): raise InputError('input must be a JSON object')
    if not isinstance(data.get('shots'),list) or len(data['shots'])<2: raise InputError('input requires at least two shots')
    project=data.get('project','Untitled')
    if not isinstance(project,str) or not project.strip(): raise InputError('project must be non-empty text')
    out=[]; ids=set(); previous_end=0.
    numeric={'energy':(0,None),'brightness':(0,1),'visual_density':(0,1),'loudness_db':(None,None),'rhythm_rate':(0,None),'annotation_confidence':(0,1),'pause_before':(0,None),'audio_intensity':(0,None)}
    textual={'mood','tone','context','shot_scale','framing','colour','composition','sound_state','narrative_function','intended_impact','visual_motif','audio_motif','rhythm_pattern'}
    for i,raw in enumerate(data['shots']):
        if not isinstance(raw,dict): raise InputError(f'shots[{i}] must be an object')
        sid=raw.get('id')
        if not isinstance(sid,str) or not sid.strip() or sid in ids: raise InputError(f'shots[{i}].id must be unique non-empty text')
        ids.add(sid); start=num(raw.get('start'),sid+'.start',0); end=num(raw.get('end'),sid+'.end',0)
        if end<=start: raise InputError(f'{sid}: end must exceed start')
        if i and start<previous_end: raise InputError('shots must be chronological and non-overlapping')
        shot=dict(raw); shot.update(start=start,end=end,duration=end-start)
        for key,(lo,hi) in numeric.items():
            if key in shot: shot[key]=num(shot[key],sid+'.'+key,lo,hi)
        for key in textual:
            if key in shot and (not isinstance(shot[key],str) or not shot[key].strip()): raise InputError(f'{sid}.{key} must be non-empty text')
        if 'emotion' in shot and shot['emotion'] not in EMOTIONS: raise InputError(f'{sid}.emotion is unsupported')
        if 'annotations' in shot and (not isinstance(shot['annotations'],dict) or any(not isinstance(k,str) for k in shot['annotations'])): raise InputError(f'{sid}.annotations must be an object')
        previous_end=end; out.append(shot)
    return out
def validate_profile(profile:Any)->dict:
    if profile is None: return json.loads(json.dumps(DEFAULT_PROFILE))
    if not isinstance(profile,dict): raise InputError('profile must be an object')
    unknown=set(profile)-{'weights','smash_cut_threshold','timing_offsets','name','description'}
    if unknown: raise InputError('unknown profile keys: '+', '.join(sorted(unknown)))
    p={**DEFAULT_PROFILE,**profile}; weights=p.get('weights')
    if not isinstance(weights,dict) or set(weights)!=WEIGHT_KEYS: raise InputError('weights must define exactly: '+', '.join(sorted(WEIGHT_KEYS)))
    clean={k:num(v,'weights.'+k,0) for k,v in weights.items()}
    if sum(clean.values())<=0: raise InputError('weights must sum to > 0')
    p['weights']=clean; p['smash_cut_threshold']=num(p.get('smash_cut_threshold'),'smash_cut_threshold',0,100)
    offsets=p.get('timing_offsets')
    if not isinstance(offsets,list) or not offsets or len(offsets)>31: raise InputError('timing_offsets must be a non-empty list of at most 31 numbers')
    p['timing_offsets']=[num(x,'timing_offsets[]',-10,10) for x in offsets]
    return p
def contrast(a,b,fields):
    hits=[k for k in fields if a.get(k) is not None and b.get(k) is not None and str(a[k]).casefold()!=str(b[k]).casefold()]
    return min(1.,len(hits)/max(1,len(fields))),hits
def _delta(a,b,key,scale):
    return min(1.,abs(float(b[key])-float(a[key]))/scale) if key in a and key in b else 0.
def analyze_transition(a,b,profile=None):
    p=validate_profile(profile); tonal,th=contrast(a,b,('mood','tone','context'))
    visual_fields=('shot_scale','framing','colour','composition','visual_motif')
    visual_hits=[k for k in visual_fields if a.get(k) is not None and b.get(k) is not None and str(a[k]).casefold()!=str(b[k]).casefold()]
    visual=min(1.,len(visual_hits)/len(visual_fields)+.5*_delta(a,b,'brightness',1)+.5*_delta(a,b,'visual_density',1))
    audio=0.; reasons=[]; sa=a.get('sound_state'); sb=b.get('sound_state')
    if sa and sb and sa.casefold()!=sb.casefold(): audio=max(audio,.65); reasons.append('sound_state_change')
    loud_delta=abs(b['loudness_db']-a['loudness_db']) if 'loudness_db' in a and 'loudness_db' in b else None
    if loud_delta is not None:
        audio=max(audio,min(1,loud_delta/24))
        if loud_delta>=12: reasons.append('large_loudness_delta')
    if sa and sb and sa.casefold() in SILENCE and sb.casefold() not in SILENCE: reasons.append('silence_to_sound')
    if sb and sa and sb.casefold() in SILENCE and sa.casefold() not in SILENCE: reasons.append('sound_to_silence')
    audio=max(audio,_delta(a,b,'audio_intensity',10)); pause_before=b.get('pause_before')
    if pause_before is not None:
        audio=max(audio,min(1,pause_before/2))
        if pause_before>=.5: reasons.append('annotated_pause_before_incoming_shot')
    da=float(a.get('duration',float(a['end'])-float(a['start']))); db=float(b.get('duration',float(b['end'])-float(b['start'])))
    if da<=0 or db<=0: raise InputError('transition shots must have positive durations')
    pacing=max(min(1,abs(db-da)/max(da,db)),_delta(a,b,'energy',10),_delta(a,b,'rhythm_rate',4))
    emotion_change=bool(a.get('emotion') and b.get('emotion') and a['emotion']!=b['emotion'])
    narrative_change=bool(a.get('narrative_function') and b.get('narrative_function') and a['narrative_function'].casefold()!=b['narrative_function'].casefold())
    parts={'tonal':tonal,'audio':audio,'visual':visual,'pacing':pacing,'emotion':float(emotion_change),'narrative':float(narrative_change)}
    weights=p['weights']; total=sum(weights.values()); score=round(100*sum(parts[k]*weights[k] for k in WEIGHT_KEYS)/total,2)
    fields=('mood','tone','context','emotion','energy','sound_state','loudness_db','shot_scale','framing','colour','composition','narrative_function','brightness','visual_density','rhythm_rate','intended_impact')
    coverage=sum(1 for key in fields if key in a and key in b)/len(fields)
    confidence=round(coverage*min(a.get('annotation_confidence',1),b.get('annotation_confidence',1)),3)
    reasons += ['tonal_'+x+'_change' for x in th]+['visual_'+x+'_change' for x in visual_hits]
    if 'brightness' in a and 'brightness' in b and abs(a['brightness']-b['brightness'])>=.35: reasons.append('brightness_discontinuity')
    if 'visual_density' in a and 'visual_density' in b and abs(a['visual_density']-b['visual_density'])>=.4: reasons.append('visual_density_discontinuity')
    if emotion_change: reasons.append('emotional_state_change')
    if narrative_change: reasons.append('narrative_function_change')
    if pacing>=.5: reasons.append('strong_pacing_disruption')
    if a.get('intended_impact') and b.get('intended_impact') and a['intended_impact']!=b['intended_impact']: reasons.append('intended_impact_shift')
    threshold=p['smash_cut_threshold']; verdict='strong_candidate' if score>=threshold else 'moderate_candidate' if score>=threshold*.65 else 'weak_candidate'
    if confidence<.25: verdict='insufficient_annotation'
    from .diagnostics_engine import diagnose
    from .timing_engine import cut_timing_options
    from .recommendation_engine import recommend
    transition={'from_shot':a['id'],'to_shot':b['id'],'cut_time':round(a['end'],3),'score':score,'confidence':confidence,'verdict':verdict,'components':{k:round(v,3) for k,v in parts.items()},'reasons':sorted(set(reasons)),'contrast_fields':{'tonal':th,'visual':visual_hits},'audio_loudness_delta_db':round(loud_delta,2) if loud_delta is not None else None,'pause_before_seconds':round(pause_before,3) if pause_before is not None else None}
    transition['timing_options']=cut_timing_options(a,p['timing_offsets']); transition['diagnostics']=diagnose(transition); transition['recommendation']=recommend(transition)
    return transition
def analyze(data,profile=None):
    data=adapt_timeline(data)
    shots=validate(data); p=validate_profile(profile); ts=[analyze_transition(a,b,p) for a,b in zip(shots,shots[1:])]
    summary={'strong_candidates':sum(t['verdict']=='strong_candidate' for t in ts),'moderate_candidates':sum(t['verdict']=='moderate_candidate' for t in ts),'weak_candidates':sum(t['verdict']=='weak_candidate' for t in ts),'insufficient_annotation':sum(t['verdict']=='insufficient_annotation' for t in ts),'mean_score':round(sum(t['score'] for t in ts)/len(ts),2),'mean_confidence':round(sum(t['confidence'] for t in ts)/len(ts),3)}
    return {'schema_version':'1.1','project':data.get('project','Untitled'),'profile':p.get('name','custom' if profile else 'balanced'),'shot_count':len(shots),'transition_count':len(ts),'summary':summary,'transitions':ts,'limitations':['Analysis uses supplied annotations and measurements; it does not inspect source video or audio.','Scores are editorial heuristics, not probabilities of audience response or measures of artistic quality.','Human review is required for motivation, comprehension, performance, accessibility, and final timing.']}
def markdown_report(r):
    lines=[f"# Smash-cut analysis: {r['project']}",'',f"Profile: {r.get('profile','custom')} | Shots: {r['shot_count']} | Transitions: {r['transition_count']}",'','## Summary']
    lines += [f"- {k.replace('_',' ').title()}: {v}" for k,v in r['summary'].items()]; lines += ['','## Transition diagnostics']
    for t in r['transitions']:
        lines += [f"### {t['from_shot']} → {t['to_shot']} at {t['cut_time']:.3f}s",f"- Verdict: {t['verdict']} | Score: {t['score']}/100 | Confidence: {t['confidence']}",'- Components: '+', '.join(f'{k} {v:.3f}' for k,v in t['components'].items()),'- Reasons: '+(', '.join(t['reasons']) or 'No strong contrast signal'),'- Recommendation: '+t['recommendation']]
        if t['diagnostics']: lines.append('- Diagnostics: '+', '.join(x['code'] for x in t['diagnostics']))
        lines += ['- Timing alternatives: '+', '.join(f"{x['cut_time']:.3f}s" for x in t['timing_options']),'']
    lines += ['## Limitations']+['- '+x for x in r['limitations']]
    return '\n'.join(lines)+'\n'
def load_profile(path,name):
    try: config=json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError,json.JSONDecodeError) as exc: raise InputError(f'cannot read profile configuration: {exc}') from exc
    profiles=config.get('profiles') if isinstance(config,dict) else None
    if not isinstance(profiles,dict) or name not in profiles: raise InputError(f'profile {name!r} not found in configuration')
    p=dict(profiles[name]); p['name']=name
    return validate_profile(p)
def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('input',type=Path); ap.add_argument('--profile',type=Path); ap.add_argument('--profile-name',choices=('balanced','comedy','drama','trailer'),default='balanced'); ap.add_argument('--profiles-config',type=Path,default=Path('config/smash-cut-profiles.json')); ap.add_argument('--format',choices=('json','markdown'),default='json'); ap.add_argument('--output',type=Path); args=ap.parse_args(argv)
    try:
        d=json.loads(args.input.read_text(encoding='utf-8'))
        p=json.loads(args.profile.read_text(encoding='utf-8')) if args.profile else (None if args.profile_name=='balanced' and not args.profiles_config.exists() else load_profile(args.profiles_config,args.profile_name))
        r=analyze(d,p); out=json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)+'\n' if args.format=='json' else markdown_report(r)
        if args.output: args.output.write_text(out,encoding='utf-8')
        else: print(out,end='')
        return 0
    except (OSError,json.JSONDecodeError,InputError) as e: ap.exit(2,f'error: {e}\n')
if __name__=='__main__': raise SystemExit(main())
