"""Controlled vocabularies and small lookup tables used by the contrast components."""
from __future__ import annotations

import re

# (valence -1..1, arousal 0..1). Rough working coordinates after the circumplex idea in
# J. A. Russell, "A circumplex model of affect" (1980). They are editorial approximations,
# not measurements, and are only used to grade how far apart two annotated emotions sit.
EMOTIONS: dict[str, tuple[float, float]] = {
    "anger": (-0.7, 0.8), "fear": (-0.7, 0.85), "joy": (0.8, 0.6), "sadness": (-0.7, 0.2),
    "surprise": (0.2, 0.9), "disgust": (-0.6, 0.5), "calm": (0.4, 0.1), "tension": (-0.4, 0.75),
    "humour": (0.7, 0.55), "absurdity": (0.1, 0.6), "seriousness": (-0.1, 0.35), "neutral": (0.0, 0.3),
}
SILENCE = frozenset({"silence", "silent", "none", "muted"})
SHOT_SCALES = ("extreme_wide", "wide", "medium_wide", "medium", "medium_close", "close_up", "extreme_close_up")
SCALE_ALIASES = {"close": "close_up", "closeup": "close_up", "long": "wide", "full": "wide", "ecu": "extreme_close_up",
                 "mid": "medium", "cu": "close_up", "ws": "wide", "ews": "extreme_wide", "mcu": "medium_close"}
IMPACT_FUNCTIONS = frozenset({"reversal", "twist", "payoff", "punchline", "reveal", "interruption", "shock", "climax"})
SETUP_FUNCTIONS = frozenset({"setup", "build", "anticipation", "establish", "calm"})


def tokens(value: str) -> frozenset[str]:
    return frozenset(t for t in re.split(r"[^a-z0-9]+", value.lower()) if len(t) >= 2)


def token_distance(a: str, b: str) -> float:
    """1 - Jaccard overlap of word tokens: 0 identical, 1 nothing shared."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0 if a.strip().lower() == b.strip().lower() else 1.0
    return 1.0 - len(ta & tb) / len(ta | tb)


def scale_index(value: str) -> int | None:
    key = re.sub(r"[\s-]+", "_", value.strip().lower())
    key = SCALE_ALIASES.get(key, key)
    return SHOT_SCALES.index(key) if key in SHOT_SCALES else None
