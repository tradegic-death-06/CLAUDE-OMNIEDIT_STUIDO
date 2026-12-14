from conftest import asset, seg
from cutaways_broll.relevance import relevance, stem, tokens
from cutaways_broll.rules import continuity, hold_fit, integrity, provenance, purpose_fit, technical
from cutaways_broll.validation import validate_asset, validate_segment


def A(**kw):
    raw = asset(**kw)
    return validate_asset({k: v for k, v in raw.items() if v is not None}, 0)  # None means "key absent"

def S(**kw): return validate_segment(seg(**kw), 0)


def test_stemmer():
    assert stem("harvesting") == stem("harvest") == "harvest"
    assert stem("sorting") == "sort" and stem("beans") == "bean" and stem("stopping") == "stop"
    assert stem("glass") == "glass"


def test_relevance_full_and_none():
    r, _ = relevance(S(), A())
    assert r == 1.0
    r, _ = relevance(S(topic="", subjects=[], need_type="show_process"), A())
    assert r is None


def test_relevance_zero_for_unrelated():
    r, _ = relevance(S(topic="rocket launch", subjects=["engineers"]), A())
    assert r == 0.0


def test_exact_topic_match_floors_at_point_nine():
    r, d = relevance(S(topic="coffee harvesting", subjects=["pilots"]), A())
    assert r >= 0.9 and d["exact_topic_match"]


def test_relevance_synonyms():
    syn = [{"harvest", "pick"}]
    plain, _ = relevance(S(topic="picking coffee", subjects=[]), A(topics=[], tags=[], actions=[], description="harvest coffee"))
    boosted, _ = relevance(S(topic="picking coffee", subjects=[]), A(topics=[], tags=[], actions=[], description="harvest coffee"), syn)
    assert boosted > plain


def test_purpose_fit_cases():
    assert purpose_fit(S(), A())[0] == 1.0
    assert purpose_fit(S(), A(purpose=["explanatory"]))[0] == 0.6
    assert purpose_fit(S(), A(purpose=["emotional_atmospheric"]))[0] == 0.2
    assert purpose_fit(S(), A(purpose=[]))[0] is None
    assert purpose_fit(S(need_type="unspecified"), A())[0] is None


def test_purpose_fit_shot_type_penalty():
    v, notes = purpose_fit(S(need_type="show_detail"), A(purpose=["detail_insert"], shot_type="wide"))
    assert v == 0.8 and notes
    assert purpose_fit(S(need_type="show_detail"), A(purpose=["detail_insert"], shot_type="macro"))[0] == 1.0


def test_continuity_missing_is_none_not_perfect():
    v, _, _ = continuity(S(location=""), A(location=""))
    assert v is None


def test_continuity_penalties():
    v, notes, tr = continuity(S(location="farm"), A(location="city"))
    assert v == 0.55 and "label_location_change" in tr
    v2, _, _ = continuity(S(need_type="establish_context", location="farm"), A(location="city"))
    assert v2 == 0.75
    v3, _, tr3 = continuity(S(screen_direction="left_to_right"), A(screen_direction="right_to_left", location=""))
    assert v3 == 0.75 and tr3
    v4, _, _ = continuity(S(time_of_day="day", continuity_group="g1"), A(time_of_day="night", continuity_group="g2"))
    assert v4 == 0.55


def test_continuity_neutral_direction_ok():
    v, _, _ = continuity(S(screen_direction="left_to_right"), A(screen_direction="toward_camera"))
    assert v == 1.0


def test_provenance_uses_only_known_parts():
    assert provenance(A(footage_kind="actual", verified_context=True)) == 1.0
    assert provenance(A(footage_kind="stock", verified_context=None)) == 0.6
    assert provenance(A(footage_kind=None, verified_context=False)) == 0.4
    a = validate_asset({"asset_id": "x", "description": "d", "duration": 3}, 0)
    assert provenance(a) is None and technical(a) is None


def test_technical_defects():
    assert technical(A(technical_quality=0.9, defects=["shaky", "noisy"])) == 0.6
    assert technical(A(technical_quality=None, defects=["shaky"])) == 0.65


def test_hold_fit_thresholds():
    a = A(duration=4)
    assert hold_fit(4, a) == 1.0 and hold_fit(8, a) == 0.5 and hold_fit(9, a) == 0.0


def test_integrity_allegation_needs_verified_actual():
    s = S(claim_type="allegation")
    assert integrity(s, A())["blocked"] == []
    assert integrity(s, A(footage_kind="stock"))["blocked"]
    assert integrity(s, A(verified_context=False))["blocked"]
    assert integrity(s, A(verified_context=None))["blocked"]


def test_integrity_specific_event_warns_and_treats():
    g = integrity(S(claim_type="specific_event"), A(footage_kind="stock", verified_context=None))
    assert not g["blocked"] and "disclose_stock_footage" in g["treatments"] and "verify_context_with_source" in g["treatments"]


def test_integrity_general_stock_is_quiet():
    g = integrity(S(claim_type="general"), A(footage_kind="stock"))
    assert g["warnings"] == [] and g["treatments"] == []


def test_integrity_rights_and_watermark():
    assert integrity(S(), A(rights="restricted"))["blocked"]
    assert integrity(S(), A(defects=["watermark"]))["blocked"]
    g = integrity(S(), A(rights="unknown"))
    assert "confirm_rights_before_delivery" in g["treatments"]
    assert integrity(S(), A(rights=None))["warnings"]


def test_disclosures_for_reconstruction_and_ai():
    assert "disclose_reconstruction" in integrity(S(), A(footage_kind="reconstruction"))["treatments"]
    assert "disclose_ai_generated" in integrity(S(), A(footage_kind="ai_generated"))["treatments"]


def test_tokens_drop_stopwords():
    assert tokens("Show the harvesting of beans") == {"harvest", "bean"}
