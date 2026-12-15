"""Strict delivery/QC profiles. Unknown keys, booleans-as-numbers and numeric strings are rejected."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_NUM = {  # key: (min, max, exclusive_min)
    "minimum_duration_seconds": (0, None), "maximum_duration_seconds": (0, None),
    "expected_width": (1, 16384), "expected_height": (1, 16384),
    "expected_frame_rate": (0, 1000), "frame_rate_tolerance": (0, 10),
    "expected_sample_rate": (1000, 768000), "vfr_tolerance": (0, 1),
}
_WHOLE = {"expected_width", "expected_height", "expected_sample_rate"}
_BOOL = ("require_audio", "allow_variable_frame_rate", "allow_interlaced", "allow_rotation_metadata",
         "require_square_pixels", "require_even_dimensions", "require_color_metadata")
_LISTS = ("allowed_codecs", "allowed_pixel_formats", "allowed_audio_codecs")
KEYS = {"profile_name", *_NUM, *_BOOL, *_LISTS}

DEFAULTS: dict[str, Any] = {
    "profile_name": "general-review", "minimum_duration_seconds": 0.05, "maximum_duration_seconds": None,
    "expected_width": None, "expected_height": None, "expected_frame_rate": None, "frame_rate_tolerance": 0.05,
    "expected_sample_rate": None, "vfr_tolerance": 0.01,
    "require_audio": False, "allow_variable_frame_rate": True, "allow_interlaced": True,
    "allow_rotation_metadata": True, "require_square_pixels": False, "require_even_dimensions": True,
    "require_color_metadata": False,
    "allowed_codecs": None, "allowed_pixel_formats": None, "allowed_audio_codecs": None,
}


class ProfileError(ValueError):
    pass


def validate_profile(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ProfileError("profile root must be a JSON object")
    extra = sorted(set(raw) - KEYS)
    if extra:
        raise ProfileError("unknown profile key(s): " + ", ".join(extra))
    out = dict(DEFAULTS)
    for key, value in raw.items():
        if value is None and key != "profile_name":
            out[key] = None
            continue
        if key == "profile_name":
            if not isinstance(value, str) or not value.strip():
                raise ProfileError("profile_name must be a non-empty string")
            out[key] = value.strip()
        elif key in _NUM:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) == float("inf"):
                raise ProfileError(f"{key} must be a number or null")
            lo, hi = _NUM[key]
            if value < lo or (hi is not None and value > hi):
                raise ProfileError(f"{key} must be between {lo} and {hi if hi is not None else 'infinity'}")
            if key in _WHOLE:
                if not float(value).is_integer():
                    raise ProfileError(f"{key} must be a whole number")
                out[key] = int(value)
            else:
                out[key] = float(value)
        elif key in _BOOL:
            if not isinstance(value, bool):
                raise ProfileError(f"{key} must be true or false")
            out[key] = value
        else:
            if not isinstance(value, list) or not value or any(not isinstance(v, str) or not v.strip() for v in value):
                raise ProfileError(f"{key} must be a non-empty list of strings or null")
            out[key] = sorted({v.strip().lower() for v in value})
    lo, hi = out["minimum_duration_seconds"], out["maximum_duration_seconds"]
    if lo is not None and hi is not None and lo > hi:
        raise ProfileError("minimum_duration_seconds must not exceed maximum_duration_seconds")
    return out


def load_profile(path: Path | None) -> dict[str, Any]:
    """Load one profile file. A file may hold one profile or {"profiles": {name: ...}} with --name."""
    if path is None:
        return dict(DEFAULTS)
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileError(f"cannot load profile {path}: {exc}") from exc
    return validate_profile(data)


PRESETS = {
    "general-review": {},
    "web-1080p": {
        "expected_width": 1920,
        "expected_height": 1080,
        "allowed_codecs": [
            "h264",
            "hevc"
        ],
        "allowed_pixel_formats": [
            "yuv420p",
            "yuv420p10le"
        ],
        "require_audio": True,
        "expected_sample_rate": 48000,
        "allow_interlaced": False,
        "allow_variable_frame_rate": False,
        "require_square_pixels": True,
        "require_color_metadata": True
    },
    "vertical-1080x1920": {
        "expected_width": 1080,
        "expected_height": 1920,
        "allowed_codecs": [
            "h264",
            "hevc"
        ],
        "allowed_pixel_formats": [
            "yuv420p"
        ],
        "require_audio": True,
        "expected_sample_rate": 48000,
        "allow_interlaced": False,
        "allow_variable_frame_rate": False,
        "allow_rotation_metadata": False,
        "require_square_pixels": True
    }
}
# config/presets.json mirrors PRESETS (a test keeps them equal) so installed wheels work without the repo checkout.


def load_preset(name: str, path: Path | None = None) -> dict[str, Any]:
    presets = PRESETS
    if path is not None:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProfileError(f"cannot load presets {path}: {exc}") from exc
        presets = data.get("presets") if isinstance(data, dict) else None
    if not isinstance(presets, dict) or name not in presets:
        raise ProfileError(f"unknown preset '{name}' (available: {', '.join(sorted(presets or {}))})")
    return validate_profile({"profile_name": name, **presets[name]})
