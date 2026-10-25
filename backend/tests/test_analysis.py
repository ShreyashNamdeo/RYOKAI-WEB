import json
from datetime import datetime
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal, Base, engine
from app.models import User, Match, Report, Job
from app.routers.auth import get_serializer
from app.services.analysis_tier1 import run_analysis

client = TestClient(app)

def test_analysis_cache(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Create user
    user = db.query(User).filter(User.riot_id == "cache_tester#0001").first()
    if not user:
        user = User(riot_id="cache_tester#0001", region="NA", plan="free")
        db.add(user)
        db.commit()
        db.refresh(user)

    serializer = get_serializer()
    cookie = serializer.dumps(user.id)

    # Create match
    match_data = {
        "match_id": "mock-cache-match-001",
        "map": "Ascent",
        "mode": "Competitive",
        "rounds": [
            {
                "round_no": 1,
                "economy": {"player": {"buy_type": "force", "credits_spent": 1500}},
                "events": {"kills": [{"time_ms": 10000, "killer": "player", "victim": "enemy"}]}
            }
        ]
    }
    match = db.query(Match).filter(Match.riot_match_id == "mock-cache-match-001").first()
    if not match:
        match = Match(
            riot_match_id="mock-cache-match-001",
            map="Ascent",
            mode="Competitive",
            started_at=datetime.utcnow(),
            data_json=json.dumps(match_data)
        )
        db.add(match)
        db.commit()
        db.refresh(match)

    # Clean any pre-existing report for this match and user
    db.query(Report).filter(Report.match_id == match.id, Report.user_id == user.id).delete()
    db.commit()

    # Ensure an initial report is completed (e.g. by running analysis)
    run_analysis(db, None, user.id, match.id)
    report_in_db = db.query(Report).filter(Report.match_id == match.id, Report.user_id == user.id).first()
    assert report_in_db is not None
    assert report_in_db.status == "done"

    client.cookies.set("session", cookie)
    # POST call 1: should return cached report
    resp1 = client.post(f"/api/analysis/{match.id}")
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1.get("cached") is True
    assert "report" in data1
    report1 = data1["report"]

    jobs_count_before_call2 = db.query(Job).count()

    # POST call 2: should return the same report without adding an extra job
    resp2 = client.post(f"/api/analysis/{match.id}")
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2.get("cached") is True
    assert "report" in data2
    report2 = data2["report"]

    jobs_count_after_call2 = db.query(Job).count()

    assert report1 == report2
    assert jobs_count_after_call2 == jobs_count_before_call2
    client.cookies.clear()

    db.close()


def test_analysis_output_schema(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    user = db.query(User).filter(User.riot_id == "schema_tester#0001").first()
    if not user:
        user = User(riot_id="schema_tester#0001", region="NA", plan="free")
        db.add(user)
        db.commit()
        db.refresh(user)

    # Rounds crafted to trigger:
    # - costly buy decisions & bad_buy habit (buy_type="force" with credits_spent < 2500, buy_type="eco" with credits_spent > 3000)
    # - good frag decision (killer="player")
    # - risky over-peek decision & over_peek habit (victim="player" within 5000ms after got_kill)
    # - costly early death decision (victim="player" without kill < 15000ms)
    rich_rounds = [
        # Round 1: force buy broke -> costly buy, player kill -> good push, over-peek death -> risky hold
        {
            "round_no": 1,
            "economy": {"player": {"buy_type": "force", "credits_spent": 1200}},
            "events": {
                "kills": [
                    {"time_ms": 10000, "killer": "player", "victim": "enemy", "weapon": "Vandal", "trade": False},
                    {"time_ms": 12000, "killer": "enemy", "victim": "player", "weapon": "Phantom", "trade": False}
                ]
            }
        },
        # Round 2: eco buy with high credits -> costly buy, early death -> costly push
        {
            "round_no": 2,
            "economy": {"player": {"buy_type": "eco", "credits_spent": 3500}},
            "events": {
                "kills": [
                    {"time_ms": 8000, "killer": "enemy", "victim": "player", "weapon": "Operator", "trade": False}
                ]
            }
        },
        # Round 3: second over-peek to trigger habit (>= 2 over_peeks)
        {
            "round_no": 3,
            "economy": {"player": {"buy_type": "full", "credits_spent": 4000}},
            "events": {
                "kills": [
                    {"time_ms": 15000, "killer": "player", "victim": "enemy", "weapon": "Vandal", "trade": False},
                    {"time_ms": 17000, "killer": "enemy", "victim": "player", "weapon": "Phantom", "trade": False}
                ]
            }
        }
    ]

    match_riot_id = "mock-schema-match-001"
    match = db.query(Match).filter(Match.riot_match_id == match_riot_id).first()
    if not match:
        match = Match(
            riot_match_id=match_riot_id,
            map="Bind",
            mode="Competitive",
            started_at=datetime.utcnow(),
            data_json=json.dumps({"match_id": match_riot_id, "rounds": rich_rounds})
        )
        db.add(match)
        db.commit()
        db.refresh(match)
    else:
        match.data_json = json.dumps({"match_id": match_riot_id, "rounds": rich_rounds})
        db.commit()

    # Clean existing report for this test match
    db.query(Report).filter(Report.match_id == match.id, Report.user_id == user.id).delete()
    db.commit()

    run_analysis(db, None, user.id, match.id)

    report = db.query(Report).filter(Report.match_id == match.id, Report.user_id == user.id).first()
    assert report is not None
    data = json.loads(report.result_json)

    # Validate decisions schema
    observed_verdicts = set()
    total_decisions = 0
    for r in data.get("rounds", []):
        for d in r.get("decisions", []):
            total_decisions += 1
            confidence = d.get("confidence")
            verdict = d.get("verdict")
            assert isinstance(confidence, (int, float)), f"Expected numeric confidence, got {type(confidence)}"
            assert 0.0 <= confidence <= 1.0, f"Decision confidence {confidence} must be between 0 and 1"
            assert verdict in ["good", "risky", "costly"], f"Unexpected verdict {verdict}"
            observed_verdicts.add(verdict)

    assert total_decisions > 0, "Expected at least one decision"
    assert observed_verdicts == {"good", "risky", "costly"}, f"Expected all three verdicts, got {observed_verdicts}"

    # Validate habits schema
    habits = data.get("habits", [])
    assert len(habits) > 0, "Expected at least one habit to be detected"
    for h in habits:
        confidence = h.get("confidence")
        assert isinstance(confidence, (int, float)), f"Expected numeric habit confidence, got {type(confidence)}"
        assert 0.0 <= confidence <= 1.0, f"Habit confidence {confidence} must be between 0 and 1"

    db.close()
