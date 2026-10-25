import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal, Base, engine
from app.models import User, Match, PlayerMatch, Report
from app.services.mock_riot import MockRiotClient

def test_different_accounts_different_data():
    Base.metadata.create_all(bind=engine)
    client_a = TestClient(app)
    client_b = TestClient(app)

    # 1. Dev login for Alpha#001
    res_a = client_a.post("/api/auth/dev-login", json={"riot_id": "Alpha#001", "region": "NA"})
    assert res_a.status_code == 200

    # 2. Dev login for Bravo#002
    res_b = client_b.post("/api/auth/dev-login", json={"riot_id": "Bravo#002", "region": "NA"})
    assert res_b.status_code == 200

    # Match IDs must differ
    matches_a = client_a.get("/api/matches/").json()
    matches_b = client_b.get("/api/matches/").json()
    m_ids_a = [m["riot_match_id"] for m in matches_a]
    m_ids_b = [m["riot_match_id"] for m in matches_b]
    assert m_ids_a != m_ids_b, "Match IDs between Alpha and Bravo must differ"

    # Stats overview numbers must differ
    stats_a = client_a.get("/api/stats/overview").json()
    stats_b = client_b.get("/api/stats/overview").json()
    
    # At least one key metric (kd, win_rate, acs, hs_percent) must differ
    stats_differ = (
        stats_a.get("kd") != stats_b.get("kd") or
        stats_a.get("win_rate") != stats_b.get("win_rate") or
        stats_a.get("acs") != stats_b.get("acs") or
        stats_a.get("hs_percent") != stats_b.get("hs_percent")
    )
    assert stats_differ, f"Stats must differ between Alpha ({stats_a}) and Bravo ({stats_b})"

    # Analysis habits must differ
    res_an_a = client_a.post(f"/api/analysis/{matches_a[0]['id']}")
    res_an_b = client_b.post(f"/api/analysis/{matches_b[0]['id']}")
    
    # Wait or fetch directly from analysis tier1 / db
    db = SessionLocal()
    from app.services.analysis_tier1 import run_analysis
    user_a = db.query(User).filter(User.riot_id == "Alpha#001").first()
    user_b = db.query(User).filter(User.riot_id == "Bravo#002").first()
    
    run_analysis(db, None, user_a.id, matches_a[0]["id"])
    run_analysis(db, None, user_b.id, matches_b[0]["id"])
    
    rep_a = db.query(Report).filter(Report.match_id == matches_a[0]["id"]).first()
    rep_b = db.query(Report).filter(Report.match_id == matches_b[0]["id"]).first()
    
    data_a = json.loads(rep_a.result_json)
    data_b = json.loads(rep_b.result_json)
    
    habits_a = [h["name"] for h in data_a.get("habits", [])]
    habits_b = [h["name"] for h in data_b.get("habits", [])]
    
    assert habits_a != habits_b or data_a.get("drill") != data_b.get("drill"), "Analysis habits or drills must differ"
    db.close()

def test_mock_profiles_and_determinism():
    client = MockRiotClient()
    prof_a = client.get_profile("Alpha#001")
    prof_b = client.get_profile("Bravo#002")
    prof_a_again = client.get_profile("Alpha#001")

    # Determinism
    assert prof_a == prof_a_again

    # Profile parameters differ in at least 2 parameters
    param_keys = ["aggression", "trade_discipline", "economy_discipline", "adaptation_rate", "clutch_composure", "utility_usage", "tempo"]
    diff_count = sum(1 for k in param_keys if prof_a[k] != prof_b[k])
    assert diff_count >= 2

def test_extended_match_schema_fields():
    from app.constants import CALLOUTS
    client = MockRiotClient()
    acc = client.get_account("SchemaCheck#001")
    match_ids = client.get_match_ids(acc["puuid"], 25)
    assert len(match_ids) == 25
    
    match = client.get_match(match_ids[0])
    for field in ["map", "agent", "mode", "score", "result", "duration", "started_at", "rounds"]:
        assert field in match, f"Missing field in match: {field}"

    rounds = match["rounds"]
    assert len(rounds) >= 13

    valid_callouts = set(CALLOUTS)
    seen_clutch = False

    for r in rounds:
        for r_field in ["side", "site", "score_before", "economy", "events", "subject_player", "winner"]:
            assert r_field in r, f"Missing field in round: {r_field}"
        
        # economy per player (credits, buy type, loadout tier)
        eco = r["economy"]
        assert "player" in eco
        assert "credits_spent" in eco["player"]
        assert "buy_type" in eco["player"]
        assert "loadout_tier" in eco["player"]

        events = r["events"]
        assert "kills" in events
        assert "damage_events" in events

        for k in events["kills"]:
            for k_field in ["location", "distance_to_nearest_ally_m", "killer_hp", "victim_hp", "headshot", "trade"]:
                assert k_field in k, f"Missing field in kill: {k_field}"
            assert k["location"] in valid_callouts, f"Invalid kill callout: {k['location']}"

        for d in events["damage_events"]:
            assert "time_ms" in d
            assert "amount" in d

        # subject-player utility used and available, first_contact_time_ms, repeek_after_contact, position callout at contact, allies_alive and enemies_alive at contact
        sp = r["subject_player"]
        for sp_field in ["utility_used", "utility_available", "first_contact_time_ms", "repeek_after_contact", "position", "allies_alive", "enemies_alive"]:
            assert sp_field in sp, f"Missing field in subject_player: {sp_field}"
        assert sp["position"] in valid_callouts, f"Invalid subject_player position: {sp['position']}"

        if r.get("clutch") is not None:
            seen_clutch = True
            assert "clutch_type" in r["clutch"]
            assert "won" in r["clutch"]

    # Across multiple matches, clutch situations should occur and callouts must be strictly in CALLOUTS
    if not seen_clutch:
        for mid in match_ids[1:]:
            m = client.get_match(mid)
            for r in m["rounds"]:
                for k in r["events"]["kills"]:
                    assert k["location"] in valid_callouts
                assert r["subject_player"]["position"] in valid_callouts
                if r.get("clutch") is not None:
                    seen_clutch = True
                    assert "clutch_type" in r["clutch"]
                    assert "won" in r["clutch"]
            if seen_clutch:
                break
    assert seen_clutch, "Clutch situation should occur across generated matches"
