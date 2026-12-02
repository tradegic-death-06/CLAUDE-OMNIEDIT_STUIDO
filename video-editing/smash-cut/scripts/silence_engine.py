def classify_silence_transition(a,b):
 x=a.get('sound_state','').casefold(); y=b.get('sound_state','').casefold(); s={'silence','silent'}
 if x in s and y not in s and y: return 'silence_to_sound'
 if y in s and x not in s and x: return 'sound_to_silence'
 if x in s and y in s: return 'silence_continues'
 return 'no_explicit_silence_transition'
