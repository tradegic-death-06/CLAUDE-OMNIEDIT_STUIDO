def analyze_emotional_impact(a,b):
 x,y=a.get('emotion'),b.get('emotion')
 return {'score':1.0 if x and y and x!=y else 0.0,'changed':bool(x and y and x!=y),'from':x,'to':y}
