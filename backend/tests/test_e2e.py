import pytest
from app.models import User
import time
import json
from app.main import app
from app.db import SessionLocal, Base, engine
from fastapi.testclient import TestClient
from app.config import settings

client = TestClient(app)

def test_end_to_end():
    from app.services.jobs import start_worker
    start_worker()
    Base.metadata.create_all(bind=engine)
    db_session = SessionLocal()
    # 0. Pre-create pro user to get 20 matches
    db_session.query(User).filter(User.riot_id == "E2E#123").delete()
    db_session.commit()
    pro_user = User(riot_id="E2E#123", region="NA", plan="pro")
    db_session.add(pro_user)
    db_session.commit()
    
    # 1. Dev login
    res = client.post("/api/auth/dev-login", json={"riot_id": "E2E#123", "region": "NA"})
    assert res.status_code == 200
    
    user = db_session.query(User).filter(User.riot_id == "E2E#123").first()
    assert user is not None
    assert client.cookies.get("session") is not None
    
    # 2. Get matches (sync should have added 25 matches)
    res = client.get("/api/matches/")
    assert res.status_code == 200
    matches = res.json()
    assert len(matches) == 25
    
    # 3. Get stats overview
    res = client.get("/api/stats/overview")
    assert res.status_code == 200
    stats = res.json()
    assert "total_matches" in stats
    assert stats["total_matches"] == 25
    
    # 4. Request analysis
    match_id = matches[0]["id"]
    from app.models import Report
    db_session.query(Report).filter(Report.match_id == match_id).delete()
    db_session.commit()
    
    res = client.post(f"/api/analysis/{match_id}")
    assert res.status_code == 200
    data = res.json()
    assert "job_id" in data
    job_id = data["job_id"]
    
    # 5. SSE Stream
    with client.stream("GET", f"/api/analysis/job/{job_id}/stream") as stream_res:
        assert stream_res.status_code == 200
        events = []
        for line in stream_res.iter_lines():
            if line and line.startswith("data: "):
                d = json.loads(line[6:])
                if "progress" in d: events.append("progress")
                if "insight" in d: events.append("insight")
                if "done" in d:
                    events.append("done")
                    report = d.get("report")
                    if report:
                        decisions = [dec for r in report.get("rounds", []) for dec in r.get("decisions", [])]
                        assert len(decisions) >= 1
                    break
        
        assert "progress" in events
        assert "insight" in events
        assert "done" in events
        
    # 6. SVG Card
    from urllib.parse import quote
    res = client.get(f"/api/card/{quote('E2E#123')}.svg")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("image/svg+xml")
    
    # 7. Post event and check traction
    # Post event anonymously or as user (cookies are sent)
    res = client.post("/api/events/", json={"name": "e2e_test_event", "props": {}, "anon_id": "anon_e2e"})
    assert res.status_code == 200
    
    # Setup admin token
    from app.config import settings
    res = client.get("/api/admin/traction", headers={"X-Admin-Token": settings.ADMIN_TOKEN})
    assert res.status_code == 200
    traction = res.json()
    assert "events_count" in traction
    assert traction["events_count"] >= 1
