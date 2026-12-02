#!/usr/bin/env python3
"""Compare cut positions with supplied tempo maps, meter, subdivisions and phrase cues.

No audio is opened or analysed. All musical events must be supplied by the user or an
external annotation process in sequence-relative seconds.
"""
from __future__ import annotations
import math
from typing import Any, Dict, List

def _finite(value: Any, name: str, minimum: float | None=None) -> float:
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    result=float(value)
    if minimum is not None and result<minimum: raise ValueError(f"{name} must be >= {minimum}")
    return result

def _tempo_segments(music: Dict[str, Any], start: float, end: float) -> List[Dict[str, float]]:
    raw=music.get("tempo_map")
    if raw is None:
        bpm=_finite(music.get("bpm"),"music.bpm",0.000001)
        if bpm>400: raise ValueError("music.bpm must be <= 400")
        offset=_finite(music.get("offset_seconds",0),"music.offset_seconds")
        return [{"start_seconds":start,"end_seconds":end,"bpm":bpm,"offset_seconds":offset}]
    if not isinstance(raw,list) or not raw: raise ValueError("music.tempo_map must be a non-empty array")
    result=[]
    for i,item in enumerate(raw):
        if not isinstance(item,dict): raise ValueError(f"tempo_map[{i}] must be an object")
        left=_finite(item.get("start_seconds"),f"tempo_map[{i}].start_seconds",0)
        right=_finite(item.get("end_seconds"),f"tempo_map[{i}].end_seconds",0)
        bpm=_finite(item.get("bpm"),f"tempo_map[{i}].bpm",0.000001)
        if bpm>400 or right<=left: raise ValueError(f"tempo_map[{i}] has invalid range or BPM")
        result.append({"start_seconds":left,"end_seconds":right,"bpm":bpm,
            "offset_seconds":_finite(item.get("offset_seconds",left),f"tempo_map[{i}].offset_seconds")})
    result.sort(key=lambda x:x["start_seconds"])
    for a,b in zip(result,result[1:]):
        if b["start_seconds"]<a["end_seconds"]-1e-9:
            raise ValueError("tempo_map segments must not overlap")
    return result

def _segment_at(segments: List[Dict[str,float]], t: float) -> Dict[str,float]:
    for segment in segments:
        if segment["start_seconds"]-1e-9<=t<segment["end_seconds"]-1e-9: return segment
    # For cuts on/outside boundaries use the nearest declared segment.
    return min(segments,key=lambda s:min(abs(t-s["start_seconds"]),abs(t-s["end_seconds"])))

def _nearest_grid(t: float, segment: Dict[str,float], beats_per_bar: int,
                  subdivision: int, meter_anchor: float | None=None) -> Dict[str,Any]:
    beat_period=60.0/segment["bpm"]
    step=beat_period/subdivision
    index=round((t-segment["offset_seconds"])/step)
    grid_time=segment["offset_seconds"]+index*step
    beat_index=math.floor((t-(segment["offset_seconds"] if meter_anchor is None else meter_anchor))/beat_period + 0.5)
    sub_index=index%subdivision
    return {"grid_time_seconds":grid_time,"offset_ms":(t-grid_time)*1000,
        "beat_number":beat_index+1,"bar_number":math.floor(beat_index/beats_per_bar)+1,
        "beat_in_bar":beat_index%beats_per_bar+1,"subdivision_index":sub_index+1,
        "subdivision_count":subdivision}

def _meter_segments(music: Dict[str,Any], start: float, end: float,
                    default_beats: int, default_unit: int) -> List[Dict[str,Any]]:
    raw=music.get("meter_map")
    if raw is None:
        return [{"start_seconds":start,"end_seconds":end,"beats_per_bar":default_beats,
            "unit":default_unit,"beat_anchor_seconds":None}]
    if not isinstance(raw,list) or not raw: raise ValueError("music.meter_map must be a non-empty array")
    result=[]
    for i,item in enumerate(raw):
        if not isinstance(item,dict): raise ValueError(f"meter_map[{i}] must be an object")
        left=_finite(item.get("start_seconds"),f"meter_map[{i}].start_seconds",0)
        right=_finite(item.get("end_seconds"),f"meter_map[{i}].end_seconds",0)
        beats=item.get("beats_per_bar"); unit=item.get("unit",4)
        if right<=left: raise ValueError(f"meter_map[{i}] end must exceed start")
        if isinstance(beats,bool) or not isinstance(beats,int) or beats<1: raise ValueError(f"meter_map[{i}].beats_per_bar must be a positive integer")
        if isinstance(unit,bool) or not isinstance(unit,int) or unit<1: raise ValueError(f"meter_map[{i}].unit must be a positive integer")
        anchor=_finite(item["beat_anchor_seconds"],f"meter_map[{i}].beat_anchor_seconds") if item.get("beat_anchor_seconds") is not None else None
        result.append({"start_seconds":left,"end_seconds":right,"beats_per_bar":beats,
            "unit":unit,"beat_anchor_seconds":anchor})
    result.sort(key=lambda x:x["start_seconds"])
    for a,b in zip(result,result[1:]):
        if b["start_seconds"]<a["end_seconds"]-1e-9: raise ValueError("meter_map segments must not overlap")
    return result

def analyze_music(timeline: Dict[str,Any], music: Dict[str,Any] | None) -> Dict[str,Any]:
    if not music:
        return {"available":False,"reason":"No musical timing metadata supplied.",
            "limitations":["No audio is analysed and no beats or musical events are detected automatically."]}
    start=float(timeline["start_seconds"]); end=float(timeline["end_seconds"])
    segments=_tempo_segments(music,start,end)
    meter=music.get("meter",{})
    if not isinstance(meter,dict): raise ValueError("music.meter must be an object")
    beats_per_bar=meter.get("beats_per_bar",music.get("beats_per_bar",4))
    meter_unit=meter.get("unit",4)
    if isinstance(meter_unit,bool) or not isinstance(meter_unit,int) or meter_unit<1:
        raise ValueError("meter.unit must be a positive integer")
    if isinstance(beats_per_bar,bool) or not isinstance(beats_per_bar,int) or beats_per_bar<1:
        raise ValueError("beats_per_bar must be a positive integer")
    meter_segments=_meter_segments(music,start,end,beats_per_bar,meter_unit)
    subdivision=music.get("subdivision",1)
    if isinstance(subdivision,bool) or not isinstance(subdivision,int) or subdivision not in (1,2,3,4,6,8):
        raise ValueError("music.subdivision must be one of 1, 2, 3, 4, 6, or 8")
    tolerance=_finite(music.get("alignment_tolerance_ms",40),"music.alignment_tolerance_ms",0)
    accents=music.get("accents",[])
    if not isinstance(accents,list): raise ValueError("music.accents must be an array")
    accent_times=[]
    for i,a in enumerate(accents):
        if isinstance(a,dict): value=a.get("time_seconds")
        else: value=a
        accent_times.append(_finite(value,f"music.accents[{i}].time_seconds",0))
    phrases=music.get("phrases",[])
    if not isinstance(phrases,list): raise ValueError("music.phrases must be an array")
    phrase_rows=[]
    for i,p in enumerate(phrases):
        if not isinstance(p,dict): raise ValueError(f"music.phrases[{i}] must be an object")
        left=_finite(p.get("start_seconds"),f"music.phrases[{i}].start_seconds",0)
        right=_finite(p.get("end_seconds"),f"music.phrases[{i}].end_seconds",0)
        if right<=left: raise ValueError(f"music.phrases[{i}] end must exceed start")
        phrase_rows.append({"id":str(p.get("id") or f"phrase-{i+1}"),"start_seconds":left,
            "end_seconds":right,"label":p.get("label"),"function":p.get("function")})
    cut_rows=[]
    for cut in timeline.get("cuts",[]):
        t=float(cut["time_seconds"]); segment=_segment_at(segments,t)
        meter_segment=_segment_at(meter_segments,t)
        grid=_nearest_grid(t,segment,meter_segment["beats_per_bar"],subdivision,meter_segment["beat_anchor_seconds"] if meter_segment["beat_anchor_seconds"] is not None else segment["offset_seconds"])
        nearest_accent=min(accent_times,key=lambda x:abs(x-t)) if accent_times else None
        nearest_phrase=min(phrase_rows,key=lambda p:min(abs(t-p["start_seconds"]),abs(t-p["end_seconds"]))) if phrase_rows else None
        cut_rows.append({"from_shot":cut["from_shot"],"to_shot":cut["to_shot"],
            "cut_time_seconds":round(t,6),"tempo_bpm":segment["bpm"],
            "beats_per_bar":meter_segment["beats_per_bar"],"meter_unit":meter_segment["unit"],
            "nearest_grid_time_seconds":round(grid["grid_time_seconds"],6),
            "offset_from_grid_ms":round(grid["offset_ms"],3),
            "absolute_offset_ms":round(abs(grid["offset_ms"]),3),
            "bar_number":grid["bar_number"],"beat_in_bar":grid["beat_in_bar"],
            "subdivision_index":grid["subdivision_index"],
            "subdivision_count":grid["subdivision_count"],
            "nearest_accent_seconds":nearest_accent,
            "distance_to_accent_ms":round(abs(t-nearest_accent)*1000,3) if nearest_accent is not None else None,
            "nearest_phrase_id":nearest_phrase["id"] if nearest_phrase else None,
            "phrase_boundary_distance_ms":round(min(abs(t-nearest_phrase["start_seconds"]),abs(t-nearest_phrase["end_seconds"]))*1000,3) if nearest_phrase else None})
    transitions=[]
    for a,b in zip(segments,segments[1:]):
        transitions.append({"time_seconds":b["start_seconds"],"from_bpm":a["bpm"],"to_bpm":b["bpm"],
            "change_bpm":round(b["bpm"]-a["bpm"],4)})
    errors=[x["absolute_offset_ms"] for x in cut_rows]
    return {"available":True,"tempo_map":segments,"meter":{"beats_per_bar":beats_per_bar,"unit":meter_unit},
        "meter_map":meter_segments,
        "subdivision":subdivision,"alignment_tolerance_ms":tolerance,"cuts":cut_rows,
        "tempo_transitions":transitions,"phrase_annotations":phrase_rows,
        "accent_count":len(accent_times),
        "cuts_within_tolerance":sum(x<=tolerance for x in errors),
        "mean_absolute_offset_ms":round(sum(errors)/len(errors),3) if errors else None,
        "limitations":["Calculations use supplied BPM, offsets, accents and phrase annotations; they do not analyse the recording.",
            "Tempo-map offsets define the local beat-grid anchor for each segment; confirm anchors at tempo changes.",
            "Swing, rubato, expressive timing, pickups, polymeter and syncopation are not inferred.",
            "A cut away from a beat, accent or phrase boundary may be intentional and musically stronger."]}
