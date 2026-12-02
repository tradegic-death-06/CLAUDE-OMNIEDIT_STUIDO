#!/usr/bin/env python3
"""Compare supplied cut positions with a mathematically defined beat grid."""
from __future__ import annotations
import math
from typing import Any, Dict

def analyze_music(timeline: Dict[str, Any], music: Dict[str, Any] | None) -> Dict[str, Any]:
    if not music:
        return {"available":False,"reason":"No BPM/offset metadata supplied.",
            "limitations":["No audio is analysed and no beats are detected automatically."]}
    bpm=music.get("bpm"); offset=music.get("offset_seconds",0); beats_per_bar=music.get("beats_per_bar",4)
    for value,name in ((bpm,"bpm"),(offset,"offset_seconds"),(beats_per_bar,"beats_per_bar")):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)):
            raise ValueError(f"music.{name} must be a finite number")
    if not 0<bpm<=400: raise ValueError("music.bpm must be > 0 and <= 400")
    if beats_per_bar<=0 or int(beats_per_bar)!=beats_per_bar: raise ValueError("music.beats_per_bar must be a positive integer")
    beat_period=60.0/float(bpm); rows=[]
    for cut in timeline["cuts"]:
        t=float(cut["time_seconds"]); beat_position=(t-float(offset))/beat_period
        nearest_index=round(beat_position); beat_time=float(offset)+nearest_index*beat_period
        error=t-beat_time; phase=nearest_index%int(beats_per_bar)
        rows.append({"from_shot":cut["from_shot"],"to_shot":cut["to_shot"],
            "cut_time_seconds":round(t,6),"nearest_beat_number":nearest_index+1,
            "bar_number":math.floor(nearest_index/int(beats_per_bar))+1,
            "beat_in_bar":phase+1,"nearest_beat_time_seconds":round(beat_time,6),
            "offset_from_beat_ms":round(error*1000,2),"absolute_offset_ms":round(abs(error)*1000,2)})
    tolerance=music.get("alignment_tolerance_ms",40)
    if isinstance(tolerance,bool) or not isinstance(tolerance,(int,float)) or not math.isfinite(float(tolerance)) or tolerance<0:
        raise ValueError("music.alignment_tolerance_ms must be a non-negative finite number")
    errors=[r["absolute_offset_ms"] for r in rows]
    return {"available":True,"bpm":float(bpm),"beat_period_seconds":round(beat_period,6),
        "offset_seconds":float(offset),"beats_per_bar":int(beats_per_bar),
        "alignment_tolerance_ms":float(tolerance),"cuts":rows,
        "cuts_within_tolerance":sum(e<=tolerance for e in errors),
        "mean_absolute_offset_ms":round(sum(errors)/len(errors),2) if errors else None,
        "limitations":["This is a mathematical comparison against the supplied BPM and offset, not audio beat detection.",
            "Tempo changes, swing, rubato, syncopation, and imperfect beat-grid metadata require manual review.",
            "A cut off the beat may be intentional and can be more expressive than strict synchronization."]}
