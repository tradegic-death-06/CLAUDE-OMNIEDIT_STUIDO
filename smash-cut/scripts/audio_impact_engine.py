"""Compare annotated sound state, loudness, silence, and audio-intensity metadata."""
SILENCE={'silence','silent','none','muted'}
def analyze_audio_impact(a,b):
    reasons=[]; score=0.; x=a.get('sound_state'); y=b.get('sound_state')
    if x and y and x.casefold()!=y.casefold(): score=.65; reasons.append('sound_state_change')
    delta=None
    if 'loudness_db' in a and 'loudness_db' in b:
        delta=abs(float(b['loudness_db'])-float(a['loudness_db'])); score=max(score,min(1,delta/24))
        if delta>=12: reasons.append('large_loudness_delta')
    if x and y and x.casefold() in SILENCE and y.casefold() not in SILENCE: reasons.append('silence_to_sound')
    if y and x and y.casefold() in SILENCE and x.casefold() not in SILENCE: reasons.append('sound_to_silence')
    if 'audio_intensity' in a and 'audio_intensity' in b: score=max(score,min(1,abs(float(b['audio_intensity'])-float(a['audio_intensity']))/10))
    pause=b.get('pause_before')
    if pause is not None:
        score=max(score,min(1,float(pause)/2))
        if pause>=.5: reasons.append('annotated_pause_before_incoming_shot')
    return {'score':round(score,3),'reasons':reasons,'loudness_delta_db':round(delta,2) if delta is not None else None,'pause_before_seconds':pause}
