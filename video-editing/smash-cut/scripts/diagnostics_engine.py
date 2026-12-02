"""Rule-based, explainable transition diagnostics."""
def diagnose(t):
    out=[]; score=t.get('score',0); confidence=t.get('confidence',0); parts=t.get('components',{})
    if confidence<.25: out.append({'code':'LOW_ANNOTATION_CONFIDENCE','severity':'warning','message':'Add annotations before relying on this score.'})
    if not t.get('reasons'): out.append({'code':'NO_EXPLICIT_CONTRAST','severity':'info','message':'No explicit contrast signal was recorded.'})
    if score>=75 and confidence>=.25 and max(parts.values(),default=0)<.35: out.append({'code':'DIFFUSE_CONTRAST','severity':'warning','message':'The aggregate is elevated but no single dimension is pronounced; inspect whether the cut reads clearly.'})
    if parts.get('audio',0)>=.85: out.append({'code':'AUDIO_SHOCK_REVIEW','severity':'warning','message':'Check playback level, dialogue intelligibility, and accessibility; avoid excessive loudness.'})
    if parts.get('visual',0)>=.8 and parts.get('tonal',0)==0: out.append({'code':'VISUAL_ONLY_DISCONTINUITY','severity':'info','message':'Visual contrast carries the transition; confirm it supports the intended beat.'})
    if parts.get('emotion',0) and not parts.get('narrative',0): out.append({'code':'EMOTION_WITHOUT_NARRATIVE_CUE','severity':'info','message':'Verify that the emotional reversal is motivated by the sequence.'})
    return out
