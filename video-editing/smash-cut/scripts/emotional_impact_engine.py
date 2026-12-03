"""Compare human-authored emotional annotations without inferring emotion."""
def analyze_emotional_impact(a,b):
    x,y=a.get('emotion'),b.get('emotion'); changed=bool(x and y and x!=y)
    ia,ib=a.get('intended_impact'),b.get('intended_impact'); intended=bool(ia and ib and ia.casefold()!=ib.casefold())
    return {'score':1.0 if changed or intended else 0.0,'changed':changed,'intended_impact_changed':intended,'from':x,'to':y}
