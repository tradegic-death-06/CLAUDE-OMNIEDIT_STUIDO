def cut_timing_options(shot,offsets=(-.5,-.25,0,.25,.5)):
 cut=float(shot['end'])
 if cut<0: raise ValueError('cut time must be non-negative')
 return [{'offset_seconds':float(x),'cut_time':round(cut+float(x),3)} for x in offsets if cut+float(x)>=float(shot['start'])]
