"""Compare annotated narrative functions and contextual expectations."""
def analyze_narrative_context(a,b):
    x,y=a.get('narrative_function'),b.get('narrative_function'); changed=bool(x and y and x.casefold()!=y.casefold())
    cx,cy=a.get('context'),b.get('context'); context_changed=bool(cx and cy and cx.casefold()!=cy.casefold())
    return {'score':1.0 if changed or context_changed else 0.0,'changed':changed,'context_changed':context_changed,'from':x,'to':y}
