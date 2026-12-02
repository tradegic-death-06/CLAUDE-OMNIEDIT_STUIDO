#!/usr/bin/env python3
"""Describe rhythmic structures in editorial cut intervals.

All results are descriptive. They do not determine whether a rhythm is effective.
"""
from __future__ import annotations
import statistics
from typing import Any, Dict, List

def _runs(values: List[float], tolerance: float) -> List[Dict[str, Any]]:
    output=[]; start=0
    for i in range(1,len(values)+1):
        if i==len(values) or abs(values[i]-values[start])>tolerance:
            if i-start>=2:
                output.append({"start_interval_index":start,"end_interval_index":i-1,
                    "count":i-start,"mean_interval_seconds":round(statistics.mean(values[start:i]),6)})
            start=i
    return output

def analyze_rhythm(timeline: Dict[str, Any]) -> Dict[str, Any]:
    cuts=timeline.get("cuts",[])
    times=[float(c["time_seconds"]) for c in cuts]
    intervals=[round(b-a,6) for a,b in zip(times,times[1:]) if b>a]
    if not intervals:
        return {"interval_count":0,"intervals_seconds":[],"mean_interval_seconds":None,
            "median_interval_seconds":None,"coefficient_of_variation":None,
            "pattern":"insufficient_data","repeated_interval_runs":[],"alternation":None,
            "cluster_count":0,"trend":"insufficient_data","transitions":[],
            "limitations":["At least two positive cut intervals are required for meaningful pattern analysis."]}
    mean=statistics.mean(intervals); median=statistics.median(intervals)
    cv=statistics.pstdev(intervals)/mean if mean else 0.0
    tolerance=max(0.035,median*0.07)
    runs=_runs(intervals,tolerance)
    if cv<0.10: pattern="regular"
    elif cv<0.24: pattern="gently_varied"
    elif cv<0.45: pattern="varied"
    else: pattern="highly_variable"
    # Alternation requires repeated short-long switching, not a single contrast.
    alternation=None
    if len(intervals)>=4:
        threshold=median
        labels=[1 if x>threshold else 0 for x in intervals]
        switches=sum(a!=b for a,b in zip(labels,labels[1:]))
        alternation={"switches":switches,"possible_alternation":switches>=len(labels)-2,
            "short_interval_mean":round(statistics.mean([x for x in intervals if x<=threshold]),6) if any(x<=threshold for x in intervals) else None,
            "long_interval_mean":round(statistics.mean([x for x in intervals if x>threshold]),6) if any(x>threshold for x in intervals) else None}
    # Clustered cutting: at least two adjacent intervals materially below the mean interval.
    clusters=[]; i=0
    while i<len(intervals):
        if intervals[i]<mean*0.65:
            j=i+1
            while j<len(intervals) and intervals[j]<mean*0.65: j+=1
            if j-i>=2: clusters.append({"start_interval_index":i,"end_interval_index":j-1,"count":j-i})
            i=j
        else: i+=1
    trend="insufficient_data"
    if len(intervals)>=4:
        mid=len(intervals)//2
        first=statistics.mean(intervals[:mid]); second=statistics.mean(intervals[mid:])
        trend="shortening_intervals" if second<first*0.85 else "lengthening_intervals" if second>first*1.15 else "no_strong_overall_trend"
    transitions=[]
    for index,(a,b) in enumerate(zip(intervals,intervals[1:])):
        ratio=b/a if a else None
        transitions.append({"after_interval_index":index,"from_seconds":a,"to_seconds":b,
            "change_ratio":round(ratio,4) if ratio is not None else None,
            "direction":"tightens" if b<a*0.85 else "opens" if b>a*1.15 else "holds"})
    return {"interval_count":len(intervals),"intervals_seconds":intervals,
        "mean_interval_seconds":round(mean,6),"median_interval_seconds":round(median,6),
        "coefficient_of_variation":round(cv,5),"pattern":pattern,
        "repeated_interval_runs":runs,"alternation":alternation,"clusters":clusters,
        "cluster_count":len(clusters),"trend":trend,"transitions":transitions,
        "limitations":["Pattern classes use transparent statistical thresholds, not genre-aware judgement.",
            "Cut intervals do not measure within-shot motion, dialogue, sound energy, performance quality, or perceived emotional pace.",
            "A possible alternating pattern is a prompt to inspect the sequence, not proof of deliberate alternation."]}
