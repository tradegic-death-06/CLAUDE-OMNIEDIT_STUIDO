def weighted_score(parts,weights):
 if not weights or any(float(v)<0 for v in weights.values()) or sum(map(float,weights.values()))<=0: raise ValueError('weights must be non-negative and sum to > 0')
 total=sum(map(float,weights.values()))
 return round(100*sum(float(parts.get(k,0))*float(v) for k,v in weights.items())/total,2)
