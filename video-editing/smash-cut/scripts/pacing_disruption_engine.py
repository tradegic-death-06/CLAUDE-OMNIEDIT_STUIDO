def analyze_pacing(a,b):
 x=float(a['end'])-float(a['start']); y=float(b['end'])-float(b['start'])
 if min(x,y)<=0: raise ValueError('durations must be positive')
 d=min(1,abs(y-x)/max(x,y)); e=min(1,abs(float(b.get('energy',0))-float(a.get('energy',0)))/10)
 return {'score':round(max(d,e),3),'duration_contrast':round(d,3),'energy_contrast':round(e,3)}
