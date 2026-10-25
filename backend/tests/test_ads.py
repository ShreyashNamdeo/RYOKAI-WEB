from fastapi.testclient import TestClient
from app.main import app, seed_db
from app.db import SessionLocal
from app.models import User
from app.routers.auth import get_serializer

client = TestClient(app)

def test_ads_slots():
    seed_db()
    db = SessionLocal()

    # 1. Page "analysis" returns nothing
    resp_analysis = client.get("/api/ads/slots?page=analysis")
    assert resp_analysis.status_code == 200
    assert resp_analysis.json() == []

    # 2. Page "home" returns slots
    resp_home = client.get("/api/ads/slots?page=home")
    assert resp_home.status_code == 200
    slots_home = resp_home.json()
    assert isinstance(slots_home, list)
    assert len(slots_home) > 0

    # 3. Pro user returns nothing for any page
    pro_user = db.query(User).filter(User.riot_id == "pro_tester#ADS").first()
    if not pro_user:
        pro_user = User(riot_id="pro_tester#ADS", region="NA", plan="pro")
        db.add(pro_user)
        db.commit()
        db.refresh(pro_user)
    else:
        pro_user.plan = "pro"
        db.commit()

    serializer = get_serializer()
    pro_cookie = serializer.dumps(pro_user.id)
    client.cookies.set("session", pro_cookie)
    resp_pro = client.get("/api/ads/slots?page=home")
    assert resp_pro.status_code == 200
    assert resp_pro.json() == []
    client.cookies.clear()

    db.close()
