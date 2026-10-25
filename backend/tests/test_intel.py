import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal, Base, engine
from app.models import User, Match, PlayerMatch, Drill
from app.services.intel.decisions import extract_decisions_from_match, evaluate_decision_safe
from app.services.intel.scoring import DIMENSION_WEIGHTS, score_intelligence
from app.services.intel.patterns import analyze_patterns
from app.services.intel.training import DRILL_CATALOG

client = TestClient(app)

def test_weights_sum_to_one_and_scores_in_range():
    assert abs(sum(DIMENSION_WEIGHTS.values()) - 1.0) < 1e-6
    for k, w in DIMENSION_WEIGHTS.items():
        assert 0.0 <= w <= 1.0

    # Test scoring intelligence output with sample decisions
    sample_decs = [
        {
            "id": "test_1",
            "round_no": 1,
            "type": "buy",
            "evaluation": {"quality": 85, "verdict": "good", "factors": []},
            "pressure": "low",
            "confidence": 0.9
        },
        {
            "id": "test_2",
            "round_no": 2,
            "type": "re-peek",
            "evaluation": {"quality": 30, "verdict": "costly", "factors": []},
            "pressure": "high",
            "confidence": 0.85
        }
    ]
    res = score_intelligence(sample_decs)
    assert 0 <= res["overall_di"] <= 100
    for dim_name, score in res["dimensions"].items():
        assert 0 <= score <= 100

def test_decision_schema_and_confidences_and_unique_recommendations():
    # Use mock client to fetch match and test decisions
    from app.services.mock_riot import MockRiotClient
    client_mock = MockRiotClient()
    match = client_mock.get_match("mock-match-test-unique")
    decs = extract_decisions_from_match(999, match)

    assert len(decs) >= 15
    rec_texts = []
    
    for d in decs:
        # Schema assertions
        assert "id" in d
        assert "match_id" in d
        assert "round_no" in d
        assert "t_ms" in d
        assert "type" in d
        assert d["type"] in ["engage", "re-peek", "hold", "rotate", "buy", "utility", "trade", "clutch", "save"]
        assert "location" in d
        assert d["pressure"] in ["low", "medium", "high"]

        # Context assertions
        ctx = d["context"]
        for c_field in ["hp", "allies_alive", "enemies_alive", "nearest_ally_m", "utility_available", "economy_tier", "score_state", "side"]:
            assert c_field in ctx

        # Behavior & Evaluation
        assert isinstance(d["behavior"], str) and len(d["behavior"]) > 5
        ev = d["evaluation"]
        assert 0 <= ev["quality"] <= 100
        assert ev["verdict"] in ["good", "risky", "costly"]
        assert isinstance(ev["factors"], list)

        # Recommendation
        rec = d["recommendation"]
        assert "action" in rec
        assert "why" in rec
        assert "expected_effect" in rec
        assert rec["basis"] == "heuristic"
        rec_texts.append(f"{rec['action']} | {rec['why']}")

        # Confidence & Data quality
        assert 0.0 <= d["confidence"] <= 1.0
        assert 0.0 <= d["data_quality"] <= 1.0

    # Assert no identical recommendation text across 20 decisions
    first_20_recs = rec_texts[:20]
    unique_count = len(set(first_20_recs))
    assert unique_count == len(first_20_recs), f"Expected all {len(first_20_recs)} recommendations to be distinct, got {unique_count} unique"

def test_null_context_fields_lower_confidence_without_crashing():
    decision = {
        "id": "dec_null_test",
        "type": "re-peek",
        "confidence": 0.85,
        "data_quality": 0.90,
        "context": {
            "hp": None,
            "allies_alive": None,
            "enemies_alive": 2,
            "nearest_ally_m": None,
            "utility_available": 1,
            "economy_tier": "full",
            "score_state": "4-4",
            "side": "attack"
        }
    }
    updated = evaluate_decision_safe(decision)
    assert updated["confidence"] < 0.85
    assert updated["confidence"] >= 0.2
    assert updated["data_quality"] < 0.90

def test_hesitation_endpoint_returns_unavailable():
    res = client.get("/api/intel/hesitation")
    assert res.status_code == 200
    data = res.json()
    assert data["available"] is False
    assert data["requires"] == "VOD analysis"

def test_intel_different_accounts_differ():
    # Dev-login as Account A & B
    client_a = TestClient(app)
    client_b = TestClient(app)

    res_a = client_a.post("/api/auth/dev-login", json={"riot_id": "IntelAlpha#NA1", "region": "NA"})
    assert res_a.status_code == 200

    res_b = client_b.post("/api/auth/dev-login", json={"riot_id": "IntelBravo#EUW", "region": "EU"})
    assert res_b.status_code == 200

    over_a = client_a.get("/api/intel/overview").json()
    over_b = client_b.get("/api/intel/overview").json()

    # DI scores, dimensions, or fingerprints must differ
    assert (
        over_a["overall_di"] != over_b["overall_di"] or
        over_a["fingerprint"]["archetype"] != over_b["fingerprint"]["archetype"] or
        over_a["fingerprint"]["vector"] != over_b["fingerprint"]["vector"]
    ), f"Intel overview should differ: {over_a} vs {over_b}"

    prof_a = client_a.get("/api/intel/profile").json()
    prof_b = client_b.get("/api/intel/profile").json()
    assert prof_a["vector"] != prof_b["vector"] or prof_a["archetype"] != prof_b["archetype"]

def test_aggressive_profile_gets_overcommitment_pattern():
    # Dev-login an aggressive profile
    client_agg = TestClient(app)
    # Riot id that generates high aggression
    res = client_agg.post("/api/auth/dev-login", json={"riot_id": "AggroDuelist#111", "region": "NA"})
    assert res.status_code == 200

    patterns = client_agg.get("/api/intel/patterns").json()
    overcommit = next((p for p in patterns if p["name"] == "Over-commitment after first contact"), None)
    assert overcommit is not None
    assert overcommit["occurrences"] >= 3

def test_drill_start_and_progress_rules():
    client_u = TestClient(app)
    client_u.post("/api/auth/dev-login", json={"riot_id": "DrillUser#999", "region": "NA"})
    
    # 1. Fetch drills (all should initially be todo or active)
    drills = client_u.get("/api/training/drills").json()
    assert len(drills) >= 4
    drill_id = drills[0]["id"]

    # 2. Start drill
    start_res = client_u.post(f"/api/training/drills/{drill_id}/start")
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "active"

    # Verify drill is active in list
    drills_after = client_u.get("/api/training/drills").json()
    started = next(d for d in drills_after if d["id"] == drill_id)
    assert started["status"] == "active"
