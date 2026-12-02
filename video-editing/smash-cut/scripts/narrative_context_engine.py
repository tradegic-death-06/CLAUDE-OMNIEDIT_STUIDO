def analyze_narrative_context(a,b):
 x,y=a.get('narrative_function'),b.get('narrative_function')
 return {'score':1.0 if x and y and x.casefold()!=y.casefold() else 0.0,'changed':bool(x and y and x.casefold()!=y.casefold())}
