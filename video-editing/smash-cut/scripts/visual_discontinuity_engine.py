"""Measure annotated visual discontinuity across composition and image attributes."""
from .smash_cut_engine import contrast
def analyze_visual_discontinuity(a,b):
    fields=('shot_scale','framing','colour','composition','visual_motif')
    base,hits=contrast(a,b,fields)
    score=min(1.,base+.5*(min(1,abs(float(b['brightness'])-float(a['brightness']))) if 'brightness' in a and 'brightness' in b else 0)+.5*(min(1,abs(float(b['visual_density'])-float(a['visual_density']))) if 'visual_density' in a and 'visual_density' in b else 0))
    return round(score,3),hits
