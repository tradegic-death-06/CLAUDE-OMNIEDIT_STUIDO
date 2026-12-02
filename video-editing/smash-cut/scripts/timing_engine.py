"""Generate safe cut-time alternatives within the outgoing shot."""
def cut_timing_options(shot,offsets=(-.5,-.25,0,.25,.5)):
    start=float(shot['start']); end=float(shot['end'])
    if start<0 or end<=start: raise ValueError('shot must have a positive duration and non-negative start')
    results=[]; seen=set()
    for raw in offsets:
        if isinstance(raw,bool) or not isinstance(raw,(int,float)): raise ValueError('offsets must be numeric')
        offset=float(raw); candidate=end+offset
        if start<=candidate<=end and round(candidate,3) not in seen:
            results.append({'offset_seconds':round(offset,3),'cut_time':round(candidate,3)}); seen.add(round(candidate,3))
    if round(end,3) not in seen: results.append({'offset_seconds':0.0,'cut_time':round(end,3)})
    return sorted(results,key=lambda item:item['cut_time'])
