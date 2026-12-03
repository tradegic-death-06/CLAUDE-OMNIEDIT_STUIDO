"""Validated weighted aggregation for normalised editorial signals."""
import math
def weighted_score(parts,weights):
    if not isinstance(parts,dict) or not isinstance(weights,dict) or not weights: raise ValueError('parts and non-empty weights must be objects')
    clean={}
    for key,value in weights.items():
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0: raise ValueError('weights must be finite and non-negative')
        component=parts.get(key,0)
        if isinstance(component,bool) or not isinstance(component,(int,float)) or not math.isfinite(component) or not 0<=component<=1: raise ValueError('component scores must be finite and within 0..1')
        clean[key]=float(value)
    total=sum(clean.values())
    if total<=0: raise ValueError('weights must sum to > 0')
    return round(100*sum(parts.get(k,0)*v for k,v in clean.items())/total,2)
