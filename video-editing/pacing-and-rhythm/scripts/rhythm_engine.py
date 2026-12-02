#!/usr/bin/env python3
"""Describe cut-interval patterns; do not infer artistic quality."""
from __future__ import annotations
import statistics
from typing import Any, Dict, List

def analyze_rhythm(timeline: Dict[str, Any]) -> Dict[str, Any]:
    times=[float(c["time_seconds"]) for c in timeline.get("cuts",[])]
    intervals=[round(b-a,6) for a,b in zip(times,times[1:]) if b>a]
    if not intervals:
        return {"interval_count":0,"intervals_seconds":[],"mean_interval_seconds":None,
            "median_interval_seconds":None,"coefficient_of_variation":None,
            "pattern":"insufficient_data","repeated_interval_runs":[],
            "trend":"insufficient_data",
            "limitations":["At least three cuts are required to describe intervals."]}
    mean=statistics.mean(intervals); median=statistics.median(intervals)
    cv=(statistics.pstdev(intervals)/mean) if mean else 0.0
    tolerance=max(0.04,median*0.08); runs=[]; run_start=0
    for i in range(1,len(intervals)+1):
        if i==len(intervals) or abs(intervals[i]-intervals[run_start])>tolerance:
            if i-run_start>=3:
                runs.append({"start_interval_index":run_start,"end_interval_index":i-1,
                    "count":i-run_start,"approx_interval_seconds":round(statistics.mean(intervals[run_start:i]),3)})
            run_start=i
    pattern="regular" if cv<0.12 else "varied" if cv<0.35 else "highly_variable"
    if len(intervals)<3:
        trend="insufficient_data"
    else:
        mid=len(intervals)//2; first=statistics.mean(intervals[:mid]); second=statistics.mean(intervals[mid:])
        trend="shortening_intervals" if second<first*0.85 else "lengthening_intervals" if second>first*1.15 else "no_strong_overall_trend"
    return {"interval_count":len(intervals),"intervals_seconds":intervals,
        "mean_interval_seconds":round(mean,3),"median_interval_seconds":round(median,3),
        "coefficient_of_variation":round(cv,4),"pattern":pattern,
        "repeated_interval_runs":runs,"trend":trend,
        "limitations":["Pattern labels are descriptive statistical groupings, not quality ratings.",
            "Cut intervals do not measure motion within shots, sound rhythm, performance, or perceived pace."]}
