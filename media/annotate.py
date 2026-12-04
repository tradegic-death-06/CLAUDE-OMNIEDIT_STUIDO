"""Run local media analysis and emit a JSON evidence pack."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .audio import analyze_audio
from .errors import MediaError
from .probe import probe_media
from .scenes import detect_scenes
from .visual import analyze_visual
from .motion import analyze_motion

def analyze(path: Path, *, scene_threshold: float = 0.30,
            visual: bool = False, motion: bool = False,
            include_audio: bool = True) -> dict:
    probe = probe_media(path)
    result = {
        "schema_version": "1.0",
        "source": {"path": str(path.resolve()), "name": path.name},
        "probe": probe,
        "scene_analysis": None,
        "audio_analysis": None,
        "visual_analysis": None,
        "motion_analysis": None,
        "limitations": [
            "This command produces an evidence pack; it does not create an edit decision list or modify source media.",
            "Detected scene boundaries are candidates and require editorial review.",
            "Semantic interpretation, action phase, emotion and narrative meaning are not inferred."
        ]
    }
    if probe["video_streams"]:
        result["scene_analysis"] = detect_scenes(path, threshold=scene_threshold)
        if visual:
            result["visual_analysis"] = analyze_visual(path)
        if motion:
            result["motion_analysis"] = analyze_motion(path)
    if include_audio and probe["audio_streams"]:
        result["audio_analysis"] = analyze_audio(path)
    return result

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scene-threshold", type=float, default=0.30)
    parser.add_argument("--visual", action="store_true", help="Enable optional OpenCV frame metrics")
    parser.add_argument("--motion", action="store_true", help="Enable optional OpenCV optical flow")
    parser.add_argument("--no-audio", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.video.resolve() == args.output.resolve():
            raise ValueError("Output path must not overwrite the source media file")
        result = analyze(args.video, scene_threshold=args.scene_threshold,
                         visual=args.visual, motion=args.motion,
                         include_audio=not args.no_audio)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    except (MediaError, ValueError, OSError) as exc:
        print(f"media-annotate: {exc}", file=sys.stderr)
        return 2
    print(f"Media evidence written to {args.output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
