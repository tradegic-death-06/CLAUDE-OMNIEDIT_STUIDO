#!/usr/bin/env python3
"""Advanced, deterministic story-structure utilities (Python standard library only).

Provides dependency-graph checks, beat-sheet extraction, scene-order comparison,
story-thread coverage, and duration statistics. These are editorial diagnostics,
not automated judgements of artistic quality.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from omniedit_common.reporting import render_json


def load_json(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError("Input must be a JSON object.")
    return value


def _scene_index(story: Dict[str, Any]) -> Tuple[Dict[str, Dict[str, Any]], List[str], List[str]]:
    scenes = story.get("scenes", [])
    if not isinstance(scenes, list):
        raise ValueError("'scenes' must be an array.")
    index: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    errors: List[str] = []
    for position, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            errors.append(f"Scene entry at position {position + 1} is not an object.")
            continue
        scene_id = str(scene.get("id") or "").strip()
        if not scene_id:
            errors.append(f"Scene entry at position {position + 1} has no id.")
            continue
        if scene_id in index:
            errors.append(f"Duplicate scene id: {scene_id}")
            continue
        index[scene_id] = scene
        order.append(scene_id)
    return index, order, errors


def dependency_graph(story: Dict[str, Any]) -> Dict[str, Any]:
    """Check explicit depends_on constraints and return a topological order if possible."""
    index, order, errors = _scene_index(story)
    outgoing: Dict[str, List[str]] = defaultdict(list)
    indegree = {scene_id: 0 for scene_id in index}
    missing: List[Dict[str, str]] = []

    for scene_id, scene in index.items():
        dependencies = scene.get("depends_on", [])
        if not isinstance(dependencies, list):
            errors.append(f"{scene_id}: depends_on must be an array.")
            continue
        for dependency in dependencies:
            dependency_id = str(dependency).strip()
            if dependency_id not in index:
                missing.append({"scene_id": scene_id, "missing_dependency": dependency_id})
                continue
            outgoing[dependency_id].append(scene_id)
            indegree[scene_id] += 1

    queue = deque(scene_id for scene_id in order if indegree[scene_id] == 0)
    topological: List[str] = []
    while queue:
        current = queue.popleft()
        topological.append(current)
        for following in outgoing[current]:
            indegree[following] -= 1
            if indegree[following] == 0:
                queue.append(following)

    cyclic = len(topological) != len(index)
    cycle_candidates = [scene_id for scene_id in order if indegree[scene_id] > 0] if cyclic else []
    return {
        "scene_order": order,
        "topological_order": topological if not cyclic else None,
        "has_cycle": cyclic,
        "cycle_candidates": cycle_candidates,
        "missing_dependencies": missing,
        "errors": errors,
        "limitations": [
            "Only explicit depends_on relationships are evaluated.",
            "A dependency is an editorial prerequisite, not proof of real-world causation.",
            "Cycle candidates identify the unresolved graph region; they do not enumerate every simple cycle."
        ]
    }


def extract_beats(story: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten scene-level and nested beat records while preserving supplied order."""
    index, order, errors = _scene_index(story)
    beats: List[Dict[str, Any]] = []
    for scene_position, scene_id in enumerate(order, start=1):
        scene = index[scene_id]
        nested = scene.get("beats")
        if nested is None:
            nested = [{
                "id": f"{scene_id}.B01",
                "label": scene.get("title", scene_id),
                "summary": scene.get("summary", ""),
                "duration_seconds": scene.get("duration_seconds")
            }]
        if not isinstance(nested, list):
            errors.append(f"{scene_id}: beats must be an array.")
            continue
        for beat_position, beat in enumerate(nested, start=1):
            if not isinstance(beat, dict):
                errors.append(f"{scene_id}: beat {beat_position} is not an object.")
                continue
            duration = beat.get("duration_seconds")
            if duration is not None and (isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration < 0):
                errors.append(f"{scene_id}: beat {beat_position} has invalid duration_seconds.")
                continue
            beats.append({
                "scene_id": scene_id,
                "scene_position": scene_position,
                "beat_id": str(beat.get("id") or f"{scene_id}.B{beat_position:02d}"),
                "label": str(beat.get("label") or beat.get("title") or f"Beat {beat_position}"),
                "summary": str(beat.get("summary") or beat.get("action") or ""),
                "function": str(beat.get("function") or ""),
                "duration_seconds": duration
            })
    known = [float(item["duration_seconds"]) for item in beats if item["duration_seconds"] is not None]
    return {
        "title": str(story.get("title") or "Untitled story"),
        "beat_count": len(beats),
        "known_duration_seconds": round(sum(known), 3),
        "beats": beats,
        "errors": errors,
        "limitations": ["Beat extraction preserves supplied order; it does not determine the ideal dramatic order."]
    }


def compare_scene_order(story: Dict[str, Any], proposed_order: Sequence[str]) -> Dict[str, Any]:
    """Compare a proposed scene order against explicit dependency and date constraints."""
    index, original_order, errors = _scene_index(story)
    proposed = [str(item) for item in proposed_order]
    duplicates = sorted({item for item in proposed if proposed.count(item) > 1})
    unknown = [item for item in proposed if item not in index]
    omitted = [item for item in original_order if item not in proposed]
    positions = {scene_id: position for position, scene_id in enumerate(proposed)}

    violations: List[Dict[str, str]] = []
    for scene_id, scene in index.items():
        for dependency in scene.get("depends_on", []) if isinstance(scene.get("depends_on", []), list) else []:
            dependency = str(dependency)
            if scene_id in positions and dependency in positions and positions[dependency] > positions[scene_id]:
                violations.append({
                    "code": "DEPENDENCY_ORDER_VIOLATION",
                    "scene_id": scene_id,
                    "related_scene_id": dependency,
                    "message": f"{dependency} is listed after {scene_id}, although {scene_id} declares it as a prerequisite."
                })

    if story.get("preserve_chronology") is True:
        dated = [(scene_id, str(index[scene_id].get("event_date"))) for scene_id in proposed
                 if scene_id in index and index[scene_id].get("event_date")]
        for (left_id, left_date), (right_id, right_date) in zip(dated, dated[1:]):
            if right_date < left_date:
                violations.append({
                    "code": "CHRONOLOGY_ORDER_VIOLATION",
                    "scene_id": right_id,
                    "related_scene_id": left_id,
                    "message": f"{right_id} has an earlier event_date than preceding scene {left_id} while preserve_chronology is enabled."
                })

    return {
        "original_order": original_order,
        "proposed_order": proposed,
        "is_complete_permutation": not duplicates and not unknown and not omitted and len(proposed) == len(original_order),
        "duplicate_ids": duplicates,
        "unknown_ids": unknown,
        "omitted_ids": omitted,
        "constraint_violations": violations,
        "errors": errors,
        "limitations": [
            "This checks only constraints explicitly encoded in the story data.",
            "Non-linear storytelling may intentionally depart from chronology; enable preserve_chronology only when chronological order is required.",
            "Passing these checks does not establish that a proposed order is dramatically effective."
        ]
    }


def pacing_statistics(story: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate descriptive duration statistics without assigning quality scores."""
    index, order, errors = _scene_index(story)
    durations: List[float] = []
    missing: List[str] = []
    for scene_id in order:
        value = index[scene_id].get("duration_seconds")
        if value is None:
            missing.append(scene_id)
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            errors.append(f"{scene_id}: invalid duration_seconds.")
        else:
            durations.append(float(value))

    total = sum(durations)
    target = story.get("intended_duration_seconds")
    variance = None
    if target is not None:
        if isinstance(target, bool) or not isinstance(target, (int, float)) or target < 0:
            errors.append("intended_duration_seconds must be a non-negative number.")
        elif target > 0:
            variance = round((total - float(target)) / float(target) * 100, 2)

    return {
        "scene_count": len(order),
        "scenes_with_duration": len(durations),
        "scenes_without_duration": missing,
        "known_total_seconds": round(total, 3),
        "mean_scene_seconds": round(statistics.mean(durations), 3) if durations else None,
        "median_scene_seconds": round(statistics.median(durations), 3) if durations else None,
        "shortest_scene_seconds": min(durations) if durations else None,
        "longest_scene_seconds": max(durations) if durations else None,
        "target_duration_seconds": target,
        "known_duration_variance_percent": variance,
        "errors": errors,
        "interpretation": "Duration statistics describe supplied estimates only; they do not measure tension, emotional impact, or whether a scene should be shorter."
    }


def analyze_threads(story: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize explicit storyline/thread appearances and declared resolutions."""
    index, order, errors = _scene_index(story)
    appearances: Dict[str, List[str]] = defaultdict(list)
    for scene_id in order:
        threads = index[scene_id].get("threads", [])
        if isinstance(threads, str):
            threads = [threads]
        if not isinstance(threads, list):
            errors.append(f"{scene_id}: threads must be an array of strings.")
            continue
        for thread in threads:
            if str(thread).strip():
                appearances[str(thread).strip()].append(scene_id)

    declared = story.get("thread_resolutions", {})
    if not isinstance(declared, dict):
        errors.append("thread_resolutions must be an object.")
        declared = {}
    results = []
    for name, scene_ids in sorted(appearances.items()):
        resolution = declared.get(name)
        results.append({
            "thread": name,
            "scene_ids": scene_ids,
            "first_scene": scene_ids[0],
            "last_scene": scene_ids[-1],
            "declared_resolution": resolution,
            "resolution_declared": bool(resolution)
        })
    declared_without_appearance = sorted(set(declared) - set(appearances))
    return {
        "thread_count": len(results),
        "threads": results,
        "declared_threads_without_scene_appearance": declared_without_appearance,
        "errors": errors,
        "limitations": ["A thread is not automatically required to resolve; the report only reflects metadata explicitly supplied by the author."]
    }


def build_advanced_report(story: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "report_version": "1.1",
        "title": str(story.get("title") or "Untitled story"),
        "dependency_graph": dependency_graph(story),
        "pacing_statistics": pacing_statistics(story),
        "story_threads": analyze_threads(story),
        "beat_map": extract_beats(story)
    }


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Advanced story-structure diagnostics.")
    parser.add_argument("input", type=Path, help="Story outline JSON.")
    parser.add_argument("--output", type=Path, help="Write JSON report to this path.")
    parser.add_argument("--order", nargs="*", help="Optional proposed scene order for constraint comparison.")
    args = parser.parse_args(argv)
    try:
        story = load_json(args.input)
        report = build_advanced_report(story)
        if args.order is not None:
            report["order_comparison"] = compare_scene_order(story, args.order)
        rendered = render_json(report)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 1 if (report["dependency_graph"]["errors"] or report["dependency_graph"]["has_cycle"] or report["dependency_graph"]["missing_dependencies"]) else 0
    except (ValueError, OSError) as exc:
        print(f"story-tools: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
