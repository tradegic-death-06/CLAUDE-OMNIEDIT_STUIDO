def analyze_audio_impact(a,b):
 reasons=[]; score=0.; x=a.get('sound_state'); y=b.get('sound_state')
 if x and y and x.casefold()!=y.casefold(): score=.65; reasons.append('sound_state_change')
 if 'loudness_db' in a and 'loudness_db' in b:
  d=abs(float(b['loudness_db'])-float(a['loudness_db'])); score=max(score,min(1,d/24))
  if d>=12: reasons.append('large_loudness_delta')
 if x and x.casefold()=='silence' and y and y.casefold()!='silence': reasons.append('silence_to_sound')
 if y and y.casefold()=='silence' and x and x.casefold()!='silence': reasons.append('sound_to_silence')
 return {'score':round(score,3),'reasons':reasons}
