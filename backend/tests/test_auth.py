from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.models import User, Match, PlayerMatch

client = TestClient(app)

def test_dev_login_and_logout():
    resp = client.post("/api/auth/dev-login", json={"riot_id": "test#123", "region": "NA"})
    assert resp.status_code == 200
    assert "session" in resp.cookies
    
    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["riot_id"] == "test#123"
    
    out_resp = client.post("/api/auth/logout")
    assert out_resp.status_code == 200
    assert "session" not in out_resp.cookies or out_resp.cookies.get("session") == '""' or not out_resp.cookies.get("session")

def test_relogin_without_logout_replaces_session():
    # 1. Login as UserOne
    resp1 = client.post("/api/auth/dev-login", json={"riot_id": "UserOne#111", "region": "NA"})
    assert resp1.status_code == 200

    me1 = client.get("/api/auth/me")
    assert me1.status_code == 200
    assert me1.json()["riot_id"] == "UserOne#111"

    # 2. Login as UserTwo directly without logout
    resp2 = client.post("/api/auth/dev-login", json={"riot_id": "UserTwo#222", "region": "NA"})
    assert resp2.status_code == 200

    me2 = client.get("/api/auth/me")
    assert me2.status_code == 200
    assert me2.json()["riot_id"] == "UserTwo#222"

def test_dev_login_sync_is_idempotent():
    riot_id = "IdempotentUser#SYNC"
    db = SessionLocal()

    # First sync via dev-login
    resp1 = client.post("/api/auth/dev-login", json={"riot_id": riot_id, "region": "NA"})
    assert resp1.status_code == 200
    
    user = db.query(User).filter(User.riot_id == riot_id).first()
    assert user is not None

    pms1 = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id).all()
    count_first = len(pms1)
    assert count_first > 0
    match_ids_first = [pm.match_id for pm in pms1]

    # Check matches in matches table
    matches_stored_first = db.query(Match).filter(Match.id.in_(match_ids_first)).count()
    assert matches_stored_first == count_first

    # Second sync via dev-login with same user
    resp2 = client.post("/api/auth/dev-login", json={"riot_id": riot_id, "region": "NA"})
    assert resp2.status_code == 200

    db.expire_all()
    pms2 = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id).all()
    count_second = len(pms2)
    match_ids_second = [pm.match_id for pm in pms2]

    # Assert exactly the same count and match IDs (each match stored once)
    assert count_first == count_second
    assert match_ids_first == match_ids_second

    matches_stored_second = db.query(Match).filter(Match.id.in_(match_ids_second)).count()
    assert matches_stored_second == count_first

    db.close()
