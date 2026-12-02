def diagnose(t):
 out=[]
 if t.get('confidence',0)<.25: out.append({'code':'LOW_ANNOTATION_CONFIDENCE','severity':'warning','message':'Add annotations before relying on the score.'})
 if not t.get('reasons'): out.append({'code':'NO_EXPLICIT_CONTRAST','severity':'info','message':'No explicit contrast reason was recorded.'})
 return out
