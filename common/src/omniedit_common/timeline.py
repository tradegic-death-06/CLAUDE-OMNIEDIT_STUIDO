"""Frame/time conversion and timeline utilities."""
from fractions import Fraction
from .models import Timeline
from .validation import validate_timeline

def _fps(value):
    fps=Fraction(str(value))
    if fps <= 0: raise ValueError("frame_rate must be positive")
    return fps

def seconds_to_frames(seconds,frame_rate,rounding="nearest"):
    value=Fraction(str(seconds))*_fps(frame_rate)
    if value < 0: raise ValueError("seconds must be non-negative")
    if rounding=="floor": return value.numerator//value.denominator
    if rounding=="ceil": return -(-value.numerator//value.denominator)
    if rounding=="nearest_even": return round(value)
    if rounding!="nearest": raise ValueError("rounding must be nearest, nearest_even, floor, or ceil")
    return int(value+Fraction(1,2))

def frames_to_seconds(frames,frame_rate):
    if isinstance(frames,bool) or not isinstance(frames,int) or frames<0: raise ValueError("frames must be a non-negative integer")
    return float(Fraction(frames,1)/_fps(frame_rate))

def ordered_shots(timeline:Timeline):
    validate_timeline(timeline)
    return sorted(timeline.shots,key=lambda x:(x.start,x.end,x.id))

def derive_duration(timeline:Timeline):
    validate_timeline(timeline)
    return float(timeline.duration if timeline.duration is not None else max(x.end for x in timeline.shots))
