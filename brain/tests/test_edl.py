from __future__ import annotations

import copy
import json
import pytest
from pathlib import Path

from omniedit_brain.edl import summarize_edl, validate_edl


EXAMPLE = {
    "schema_version": "1.0",
    "project": {"title": "Evidence-led assembly", "format": "documentary"},
    "frame_rate": 25,
    "timeline_duration_seconds": 12,
    "sources": [
        {"id": "camera-a", "uri": "media/interview.mp4", "duration_seconds": 90},
        {"id": "camera-b", "uri": "media/establishing.mp4", "duration_seconds": 30},
    ],
    "clips": [
        {"id": "C01", "source_id": "camera-b", "source_in_seconds": 2, "source_out_seconds": 5, "timeline_start_seconds": 0, "track": "V1", "role": "establishing", "evidence_refs": ["scene:001"]},
        {"id": "C02", "source_id": "camera-a", "source_in_seconds": 18, "source_out_seconds": 27, "timeline_start_seconds": 3, "track": "V1", "role": "interview", "editorial_intent": "Introduce the central question", "rationale": "The supplied transcript marks this as the first complete answer", "evidence_refs": ["transcript:line-14"]},
    ],
    "decisions": [{"id": "D01", "statement": "Open with place before interview"}],
    "assumptions": [],
    "unresolved_questions": ["Confirm whether the establishing shot is geographically accurate"],
}


def codes(document):
    return {item["code"] for item in validate_edl(document)}


def test_valid_edl_and_summary():
    assert validate_edl(EXAMPLE) == []
    summary = summarize_edl(EXAMPLE)
    assert summary["valid"] is True
    assert summary["clip_count"] == 2
    assert summary["source_count"] == 2
    assert summary["calculated_duration_seconds"] == 12


def test_rejects_unknown_source_and_duplicate_ids():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"][1]["source_id"] = "missing"
    doc["clips"][1]["id"] = "C01"
    found = codes(doc)
    assert "UNKNOWN_SOURCE" in found
    assert "DUPLICATE_CLIP_ID" in found


def test_rejects_source_out_of_bounds_and_negative_time():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"][0]["source_out_seconds"] = 31
    doc["clips"][0]["timeline_start_seconds"] = -1
    found = codes(doc)
    assert "SOURCE_OUT_OF_BOUNDS" in found
    assert "NEGATIVE_TIMELINE_START" in found


def test_rejects_same_track_overlap_but_allows_other_tracks():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"][1]["timeline_start_seconds"] = 2
    assert "SAME_TRACK_OVERLAP" in codes(doc)
    doc["clips"][1]["track"] = "V2"
    assert "SAME_TRACK_OVERLAP" not in codes(doc)


def test_supports_split_audio_tracks_and_picture_provenance():
    doc = copy.deepcopy(EXAMPLE)
    doc["sources"].append({"id": "audio-1", "uri": "media/interview.wav", "duration_seconds": 40, "media_type": "audio"})
    doc["clips"].append({
        "id": "A01", "source_id": "audio-1", "media_kind": "audio",
        "source_in_seconds": 4, "source_out_seconds": 6,
        "timeline_start_seconds": 2.5, "track": "A1",
        "source_context_clip_id": "C02", "role": "dialogue-prelap",
        "editorial_intent": "Introduce incoming dialogue before the picture cut",
        "evidence_refs": ["transcript:line-14"]
    })
    assert validate_edl(doc) == []
    summary = summarize_edl(doc)
    assert summary["audio_clip_count"] == 1
    assert summary["video_clip_count"] == 2
    doc["clips"][-1]["source_context_clip_id"] = "missing-picture"
    assert "UNKNOWN_SOURCE_CONTEXT_CLIP" in codes(doc)


def test_rejects_timeline_duration_shorter_than_last_clip():
    doc = copy.deepcopy(EXAMPLE)
    doc["timeline_duration_seconds"] = 10
    assert "TIMELINE_DURATION_TOO_SHORT" in codes(doc)


def test_preserves_unknown_fields_and_evidence_refs():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"][0]["creative_note"] = "Human-approved hold"
    assert validate_edl(doc) == []
    assert doc["clips"][0]["creative_note"] == "Human-approved hold"
    assert doc["clips"][0]["evidence_refs"] == ["scene:001"]


def test_schema_is_valid_and_example_conforms():
    import jsonschema
    schema_path = Path(__file__).parents[1] / "src" / "omniedit_brain" / "schemas" / "edl.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(EXAMPLE, schema)
    example_path = Path(__file__).parents[1] / "examples" / "documentary-assembly.edl.json"
    jsonschema.validate(json.loads(example_path.read_text(encoding="utf-8")), schema)


def test_cli_validation_exit_codes(tmp_path):
    from omniedit_brain.cli import main
    valid = tmp_path / "valid.json"
    valid.write_text(json.dumps(EXAMPLE), encoding="utf-8")
    assert main([str(valid)]) == 0
    invalid = tmp_path / "invalid.json"
    bad = copy.deepcopy(EXAMPLE)
    bad["clips"][1]["source_id"] = "missing"
    invalid.write_text(json.dumps(bad), encoding="utf-8")
    assert main([str(invalid)]) == 1


def test_rejects_nested_same_track_overlaps():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"] = [
        {"id": "outer", "source_id": "camera-a", "source_in_seconds": 0, "source_out_seconds": 20, "timeline_start_seconds": 0, "track": "V1"},
        {"id": "inner-a", "source_id": "camera-a", "source_in_seconds": 20, "source_out_seconds": 21, "timeline_start_seconds": 1, "track": "V1"},
        {"id": "inner-b", "source_id": "camera-a", "source_in_seconds": 21, "source_out_seconds": 22, "timeline_start_seconds": 2, "track": "V1"},
    ]
    assert "SAME_TRACK_OVERLAP" in codes(doc)


def test_summary_does_not_crash_on_invalid_unhashable_track():
    doc = copy.deepcopy(EXAMPLE)
    doc["clips"][0]["track"] = ["not", "a", "track"]
    summary = summarize_edl(doc)
    assert summary["valid"] is False
    assert summary["issue_count"] > 0


def edl_11():
    doc = copy.deepcopy(EXAMPLE)
    doc["schema_version"] = "1.1"
    doc["sources"].append({"id": "music", "uri": "media/music.wav", "duration_seconds": 60, "media_type": "audio"})
    doc["clips"][0]["speed"] = 1.25
    doc["clips"][0]["transform"] = {"crop": {"x": 0.1, "y": 0.1, "width": 0.8, "height": 0.8}, "zoom": 1.2, "position": {"x": 0.5, "y": 0.5}}
    doc["clips"][0]["audio"] = {"gain_db": -3, "fade_in_seconds": 0.5, "fade_out_seconds": 0.5, "replace_source_id": "music", "replace_source_in_seconds": 2}
    doc["clips"][0]["regions"] = [{"operation": "inpaint", "x": 0.2, "y": 0.2, "width": 0.1, "height": 0.1, "start_seconds": 0, "end_seconds": 1}]
    doc["clips"][0]["text"] = {"content": "Chapter one", "font_file": "fonts/test.ttf"}
    doc["clips"][1]["timeline_start_seconds"] = 2.5
    doc["transitions"] = [{"id": "T1", "type": "dissolve", "from_clip_id": "C01", "to_clip_id": "C02", "duration_seconds": 0.5}]
    doc["title_clips"] = [{"id": "TITLE1", "timeline_start_seconds": 0, "duration_seconds": 2, "text": "Opening", "style": {"font_file": "fonts/test.ttf"}}]
    return doc


def test_edl_10_remains_backward_compatible():
    assert validate_edl(EXAMPLE) == []


def test_edl_11_accepts_all_declared_editorial_features():
    assert validate_edl(edl_11()) == []


def test_edl_11_validates_transition_references_and_duration():
    doc = edl_11()
    doc["transitions"][0]["to_clip_id"] = "missing"
    doc["transitions"][0]["duration_seconds"] = -0.1
    found = codes(doc)
    assert "INVALID_TRANSITION_CLIPS" in found
    assert "INVALID_TRANSITION_DURATION" in found


def test_edl_11_validates_constant_speed_and_speed_ramps():
    doc = edl_11()
    doc["clips"][0]["speed"] = 0
    assert "INVALID_SPEED" in codes(doc)
    doc = edl_11()
    doc["clips"][0]["speed"] = {"mode": "ramp", "keyframes": [
        {"time_seconds": 1, "speed": 1}, {"time_seconds": 0.5, "speed": 2}]}
    assert "INVALID_SPEED_KEYFRAME_TIME" in codes(doc)


def test_edl_11_validates_crop_zoom_and_position():
    doc = edl_11()
    doc["clips"][0]["transform"]["crop"] = {"x": 0.8, "y": 0, "width": 0.4, "height": 1}
    doc["clips"][0]["transform"]["zoom"] = 0
    doc["clips"][0]["transform"]["position"] = {"x": "left", "y": 0}
    found = codes(doc)
    assert "INVALID_CROP" in found
    assert "INVALID_ZOOM" in found
    assert "INVALID_POSITION" in found


def test_edl_11_validates_audio_gain_fades_and_replacement():
    doc = edl_11()
    doc["clips"][0]["audio"] = {"gain_db": 40, "fade_in_seconds": 5, "fade_out_seconds": 5,
                                 "replace_source_id": "not-audio"}
    found = codes(doc)
    assert "INVALID_AUDIO_GAIN" in found
    assert "INVALID_AUDIO_FADES" in found
    assert "INVALID_AUDIO_REPLACEMENT" in found


def test_edl_11_validates_inpaint_and_delogo_regions():
    doc = edl_11()
    doc["clips"][0]["regions"] = [{"operation": "crop", "x": 0.9, "y": 0.9, "width": 0.5, "height": 0.5}]
    found = codes(doc)
    assert "INVALID_REGION_OPERATION" in found
    assert "INVALID_REGION_BOUNDS" in found


def test_edl_11_validates_text_and_title_clips():
    doc = edl_11()
    doc["clips"][0]["text"] = {"content": " ", "font_file": "fonts/test.ttf"}
    doc["title_clips"][0]["duration_seconds"] = -1
    found = codes(doc)
    assert "INVALID_TITLE_TEXT" in found
    assert "INVALID_TITLE_TIMING" in found


def test_edl_11_schema_accepts_all_features_and_rejects_bad_values():
    import jsonschema
    schema_path = Path(__file__).parents[1] / "src" / "omniedit_brain" / "schemas" / "edl.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(edl_11(), schema)
    bad = edl_11()
    bad["clips"][0]["speed"] = -1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, schema)



def test_edl_11_accepts_zero_length_transition_as_hard_cut():
    doc = edl_11()
    doc["transitions"][0]["duration_seconds"] = 0
    doc["clips"][1]["timeline_start_seconds"] = 3
    assert "INVALID_TRANSITION_DURATION" not in codes(doc)


def test_edl_11_validates_transform_keyframes_and_rotation():
    doc = edl_11()
    doc["clips"][0]["transform"]["rotation_degrees"] = 12
    doc["clips"][0]["transform"]["keyframes"] = [
        {"time_seconds": 0, "zoom": 1.0, "position": {"x": 0, "y": 0}, "rotation_degrees": 0},
        {"time_seconds": 2, "zoom": 1.5, "position": {"x": 0.1, "y": -0.1}, "rotation_degrees": 20},
    ]
    assert "INVALID_TRANSFORM_KEYFRAME_TIME" not in codes(doc)
    doc["clips"][0]["transform"]["keyframes"][1]["time_seconds"] = -1
    assert "INVALID_TRANSFORM_KEYFRAME_TIME" in codes(doc)


def test_edl_11_requires_explicit_font_file_for_text_and_titles():
    doc = edl_11()
    del doc["clips"][0]["text"]["font_file"]
    del doc["title_clips"][0]["style"]["font_file"]
    found = codes(doc)
    assert "INVALID_TITLE_TEXT" in found


def speed_doc(speed, next_start, transition=None, declared=12):
    """Clip C01 (source 0-4, given speed) followed by C02 on the same track."""
    doc = copy.deepcopy(EXAMPLE)
    doc["schema_version"] = "1.1"
    doc["timeline_duration_seconds"] = declared
    doc["clips"] = [
        {"id": "C01", "source_id": "camera-b", "source_in_seconds": 0, "source_out_seconds": 4,
         "timeline_start_seconds": 0, "track": "V1", "speed": speed},
        {"id": "C02", "source_id": "camera-a", "source_in_seconds": 0, "source_out_seconds": 4,
         "timeline_start_seconds": next_start, "track": "V1"}]
    if transition is not None:
        doc["transitions"] = [{"id": "T1", "type": "dissolve", "from_clip_id": "C01", "to_clip_id": "C02",
                               "duration_seconds": transition}]
    return doc


def test_sped_up_clip_with_transition_has_no_false_overlap():
    # 4 s of source at 2x occupies 2 s; a 0.5 s dissolve into C02 means C02 starts at 1.5 s.
    assert validate_edl(speed_doc(2, 1.5, transition=0.5)) == []


def test_slowed_clip_that_now_runs_into_the_next_clip_is_reported():
    # 4 s of source at 0.5x occupies 8 s, so a clip starting at 5 s really overlaps it.
    assert "SAME_TRACK_OVERLAP" in codes(speed_doc(0.5, 5))
    assert "SAME_TRACK_OVERLAP" not in codes(speed_doc(0.5, 8))


def test_timeline_duration_check_uses_the_sped_up_length():
    assert "TIMELINE_DURATION_TOO_SHORT" not in codes(speed_doc(2, 2, declared=6))
    assert "TIMELINE_DURATION_TOO_SHORT" in codes(speed_doc(0.5, 8, declared=10))


def test_speed_ramp_span_integrates_the_ramp():
    from omniedit_brain.edl import _timeline_span
    ramp = {"mode": "ramp", "keyframes": [{"time_seconds": 0, "speed": 1}, {"time_seconds": 2, "speed": 2}]}
    assert _timeline_span(0, 2, ramp) == pytest.approx(2 * 0.6931471805599453, rel=1e-6)
    flat = {"mode": "ramp", "keyframes": [{"time_seconds": 0, "speed": 2}, {"time_seconds": 2, "speed": 2}]}
    assert _timeline_span(0, 2, flat) == pytest.approx(1.0)


def test_malformed_speed_falls_back_to_source_span_and_is_reported_elsewhere():
    from omniedit_brain.edl import _timeline_span
    assert _timeline_span(0, 4, "fast") == 4
    assert _timeline_span(0, 4, {"mode": "ramp", "keyframes": [{"time_seconds": 3, "speed": 1}, {"time_seconds": 1, "speed": 2}]}) == 4
    assert "INVALID_SPEED" in codes(speed_doc(-1, 5))


def test_speed_is_only_a_timeline_feature_from_edl_11():
    doc = speed_doc(0.5, 5)
    doc["schema_version"] = "1.0"
    assert "SAME_TRACK_OVERLAP" not in codes(doc)
