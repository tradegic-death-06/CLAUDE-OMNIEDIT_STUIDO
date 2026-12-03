"""Classify silence transitions from supplied sound-state annotations."""
SILENCE={'silence','silent','none','muted'}
def classify_silence_transition(a,b):
    x=a.get('sound_state','').casefold(); y=b.get('sound_state','').casefold()
    if x in SILENCE and y not in SILENCE and y: return 'silence_to_sound'
    if y in SILENCE and x not in SILENCE and x: return 'sound_to_silence'
    if x in SILENCE and y in SILENCE: return 'silence_continues'
    return 'no_explicit_silence_transition'
