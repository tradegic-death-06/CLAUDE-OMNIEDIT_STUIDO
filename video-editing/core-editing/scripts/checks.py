"""Per-file technical checks against a validated profile."""
from __future__ import annotations

from typing import Any

from .findings import Finding, sort_key
from .probe import summarise

COLOR_FIELDS = ("color_range", "color_space", "color_primaries", "color_transfer")
UNKNOWN = {None, "", "unknown", "unspecified", "N/A"}


def _f(sev: str, code: str, path: str, msg: str, **ev: Any) -> Finding:
    return Finding(sev, code, path, msg, ev)


def check_file(item: dict[str, Any], profile: dict[str, Any], probed: bool = True) -> list[Finding]:
    path = item.get("path", "")
    out: list[Finding] = []
    kind = item.get("kind")
    if item.get("size_bytes") == 0:
        return [_f("error", "EMPTY_FILE", path, f"{kind or 'media'} file is empty.")]
    if kind == "image" or kind == "other":
        return out
    if item.get("probe_error"):
        return [_f("error", "PROBE_FAILED", path, "Could not read media metadata.", error=item["probe_error"])]
    meta = item.get("probe")
    if not isinstance(meta, dict):
        if probed:
            out.append(_f("warning", "PROBE_MISSING", path, "No technical probe data."))
        return out
    s = summarise(meta)
    if not s["stream_count"]:
        return [_f("error", "NO_STREAMS", path, "No media streams detected.")]
    dur = s["duration"]
    if dur is None:
        out.append(_f("warning", "DURATION_UNAVAILABLE", path, "Container reports no usable duration."))
    elif dur <= 0:
        out.append(_f("error", "INVALID_DURATION", path, "Duration is not positive.", duration=dur))
    else:
        lo, hi = profile["minimum_duration_seconds"], profile["maximum_duration_seconds"]
        if lo is not None and dur < lo:
            out.append(_f("warning", "SHORT_DURATION", path, "Below configured minimum duration.", duration=dur, minimum=lo))
        if hi is not None and dur > hi:
            out.append(_f("warning", "LONG_DURATION", path, "Above configured maximum duration.", duration=dur, maximum=hi))
    v, a = s["video"], s["audio"]
    if kind == "video" and not v:
        out.append(_f("error", "VIDEO_STREAM_MISSING", path, "Video extension but no video stream."))
    if kind == "audio" and not a:
        out.append(_f("error", "AUDIO_STREAM_MISSING", path, "Audio extension but no audio stream."))
    if kind == "video" and v and not a and profile["require_audio"]:
        out.append(_f("warning", "AUDIO_MISSING", path, "Profile requires audio but the file has none."))
    if s["video_streams"] > 1:
        out.append(_f("info", "MULTIPLE_VIDEO_STREAMS", path, "More than one video stream; only the first is checked.", count=s["video_streams"]))
    if v:
        out += _video(path, v, profile)
    if a:
        out += _audio(path, a, profile)
    return out


def _video(path: str, v: dict, p: dict) -> list[Finding]:
    out: list[Finding] = []
    for field, code in (("width", "WIDTH_MISMATCH"), ("height", "HEIGHT_MISMATCH")):
        exp, act = p["expected_" + field], v[field]
        if exp is not None and act is not None and act != exp:
            out.append(_f("warning", code, path, f"{field} differs from configured target.", actual=act, expected=exp))
    avg, nominal = v["avg_fps"], v["nominal_fps"]
    exp = p["expected_frame_rate"]
    if exp is not None:
        if not avg:
            out.append(_f("info", "FRAME_RATE_UNAVAILABLE", path, "Average frame rate could not be read."))
        elif abs(avg - exp) > p["frame_rate_tolerance"]:
            out.append(_f("warning", "FRAME_RATE_MISMATCH", path, "Frame rate differs from target.", actual=round(avg, 4), expected=exp))
    if avg and nominal and abs(avg - nominal) / nominal > p["vfr_tolerance"]:
        out.append(_f("info" if p["allow_variable_frame_rate"] else "warning", "VARIABLE_FRAME_RATE", path,
                      "Average and nominal frame rates differ; likely variable frame rate (common for phone and screen capture). "
                      "Conform or transcode to constant frame rate before editing.",
                      average=round(avg, 4), nominal=round(nominal, 4)))
    fo = (v["field_order"] or "").lower()
    if fo not in ("", "progressive", "unknown"):
        out.append(_f("info" if p["allow_interlaced"] else "warning", "INTERLACED", path,
                      "Interlaced field order; deinterlace if the delivery is progressive.", field_order=fo))
    rot = v["rotation"]
    if rot not in (None, 0.0):
        out.append(_f("info" if p["allow_rotation_metadata"] else "warning", "ROTATION_METADATA", path,
                      "Display rotation is stored as metadata; applications differ in honouring it.", rotation=rot))
    sar = v["sar"]
    if sar not in (None, "", "N/A", "1:1", "0:1"):
        out.append(_f("warning" if p["require_square_pixels"] else "info", "NON_SQUARE_PIXELS", path,
                      "Pixel aspect ratio is not 1:1; the displayed shape differs from the stored size.", sar=sar))
    w, h = v["width"], v["height"]
    if p["require_even_dimensions"] and isinstance(w, int) and isinstance(h, int) and (w % 2 or h % 2):
        out.append(_f("warning", "ODD_DIMENSIONS", path, "Odd width or height; 4:2:0 encoders need even dimensions.", width=w, height=h))
    if p["allowed_codecs"] and v["codec"] and v["codec"].lower() not in p["allowed_codecs"]:
        out.append(_f("warning", "CODEC_NOT_ALLOWED", path, "Video codec is outside the profile.", actual=v["codec"], allowed=p["allowed_codecs"]))
    if p["allowed_pixel_formats"] and v["pix_fmt"] and v["pix_fmt"].lower() not in p["allowed_pixel_formats"]:
        out.append(_f("warning", "PIXEL_FORMAT_NOT_ALLOWED", path, "Pixel format is outside the profile.", actual=v["pix_fmt"], allowed=p["allowed_pixel_formats"]))
    if p["require_color_metadata"]:
        missing = [k for k in COLOR_FIELDS if v[k] in UNKNOWN]
        if missing:
            out.append(_f("warning", "COLOR_METADATA_MISSING", path, "Colour tags are missing; players may guess the wrong range or matrix.", missing=missing))
    return out


def _audio(path: str, a: dict, p: dict) -> list[Finding]:
    out: list[Finding] = []
    exp = p["expected_sample_rate"]
    if exp is not None and a["sample_rate"] is not None and abs(a["sample_rate"] - exp) > 0.5:
        out.append(_f("warning", "SAMPLE_RATE_MISMATCH", path, "Audio sample rate differs from target.", actual=a["sample_rate"], expected=exp))
    if p["allowed_audio_codecs"] and a["codec"] and a["codec"].lower() not in p["allowed_audio_codecs"]:
        out.append(_f("warning", "AUDIO_CODEC_NOT_ALLOWED", path, "Audio codec is outside the profile.", actual=a["codec"], allowed=p["allowed_audio_codecs"]))
    return out


def check_consistency(files: list[dict[str, Any]]) -> list[Finding]:
    """Cross-file findings that matter when clips are cut together."""
    out: list[Finding] = []
    vids = [(f["path"], summarise(f["probe"])) for f in files if f.get("kind") == "video" and isinstance(f.get("probe"), dict)]
    vids = [(p, s) for p, s in vids if s["video"]]
    def spread(values: dict) -> dict:
        groups: dict[Any, list[str]] = {}
        for path, value in values.items():
            groups.setdefault(value, []).append(path)
        return groups
    fps = spread({p: round(s["video"]["avg_fps"], 2) for p, s in vids if s["video"]["avg_fps"]})
    if len(fps) > 1:
        out.append(_f("warning", "MIXED_FRAME_RATES", ".", "Clips use different frame rates; plan conforming before cutting.",
                      groups={str(k): sorted(v)[:5] for k, v in fps.items()}, counts={str(k): len(v) for k, v in fps.items()}))
    res = spread({p: f"{s['video']['width']}x{s['video']['height']}" for p, s in vids if s["video"]["width"]})
    if len(res) > 1:
        out.append(_f("info", "MIXED_RESOLUTIONS", ".", "Clips use different resolutions.", counts={k: len(v) for k, v in res.items()}))
    auds = [(f["path"], summarise(f["probe"])) for f in files if isinstance(f.get("probe"), dict)]
    rates = spread({p: s["audio"]["sample_rate"] for p, s in auds if s["audio"] and s["audio"]["sample_rate"]})
    if len(rates) > 1:
        out.append(_f("warning", "MIXED_SAMPLE_RATES", ".", "Audio sample rates differ; sync and quality depend on how the NLE resamples.",
                      counts={str(k): len(v) for k, v in rates.items()}))
    sig: dict[tuple, list[str]] = {}
    for f in files:
        if f.get("kind") in ("video", "audio") and f.get("size_bytes") and isinstance(f.get("probe"), dict):
            d = summarise(f["probe"])["duration"]
            if d:
                sig.setdefault((f["size_bytes"], round(d, 3)), []).append(f["path"])
    for paths in sig.values():
        if len(paths) > 1:
            out.append(_f("info", "POSSIBLE_DUPLICATE_FILE", sorted(paths)[0], "Same size and duration as another file; compare checksums before deleting either.", paths=sorted(paths)))
    return sorted(out, key=sort_key)


def validate(data: dict[str, Any], profile: dict[str, Any] | None = None) -> list[Finding]:
    from .profiles import validate_profile
    prof = validate_profile(profile or {}) if not _is_full(profile) else profile
    probed = data.get("probed", True)
    findings: list[Finding] = []
    for item in data.get("files", []):
        findings += check_file(item, prof, probed)
    findings += [f if isinstance(f, Finding) else Finding(**f) for f in data.get("scan_findings", [])]
    findings += check_consistency(data.get("files", []))
    return sorted(findings, key=sort_key)


def _is_full(profile: dict | None) -> bool:
    return isinstance(profile, dict) and "require_audio" in profile
