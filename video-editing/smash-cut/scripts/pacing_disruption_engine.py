"""Compare shot duration, energy, and annotated rhythmic rate."""
def analyze_pacing(a,b):
    x=float(a['end'])-float(a['start']); y=float(b['end'])-float(b['start'])
    if min(x,y)<=0: raise ValueError('durations must be positive')
    duration=min(1,abs(y-x)/max(x,y)); energy=min(1,abs(float(b.get('energy',0))-float(a.get('energy',0)))/10)
    rhythm=min(1,abs(float(b.get('rhythm_rate',0))-float(a.get('rhythm_rate',0)))/4)
    return {'score':round(max(duration,energy,rhythm),3),'duration_contrast':round(duration,3),'energy_contrast':round(energy,3),'rhythm_contrast':round(rhythm,3)}
