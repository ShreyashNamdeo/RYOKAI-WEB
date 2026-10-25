import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal, Base, engine
from app.models import User, Event
from app.config import settings

client = TestClient(app)

def test_unauthenticated_event_creates_no_row_in_users():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    users_before = db.query(User).count()
    
    # Ensure no session cookie
    client.cookies.clear()
    
    res = client.post("/api/events/", json={
        "name": "page_view",
        "props": {"page": "home"},
        "anon_id": "anon_unauth_001"
    })
    assert res.status_code == 200
    
    users_after = db.query(User).count()
    assert users_after == users_before, "Unauthenticated event should not create any row in users"
    
    event = db.query(Event).filter(Event.anon_id == "anon_unauth_001").first()
    assert event is not None
    assert event.user_id is None
    db.close()

def test_two_events_from_one_anon_id_count_as_1_visitor():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    client.cookies.clear()
    
    unique_anon_id = "anon_visitor_unique_99"
    # Send two page_view events from the same anon_id
    res1 = client.post("/api/events/", json={
        "name": "page_view",
        "props": {"page": "home"},
        "anon_id": unique_anon_id
    })
    assert res1.status_code == 200

    res2 = client.post("/api/events/", json={
        "name": "page_view",
        "props": {"page": "dashboard"},
        "anon_id": unique_anon_id
    })
    assert res2.status_code == 200

    # Query traction endpoint
    res_admin = client.get("/api/admin/traction", headers={"X-Admin-Token": settings.ADMIN_TOKEN})
    assert res_admin.status_code == 200
    data = res_admin.json()
    assert "visitors" in data
    
    visitors_with_this_anon = db.query(Event.anon_id).filter(
        Event.user_id.is_(None),
        Event.name == "page_view",
        Event.anon_id == unique_anon_id
    ).distinct().count()
    assert visitors_with_this_anon == 1
    db.close()

def test_logged_in_user_events_carry_their_user_id():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Dev login to authenticate
    login_res = client.post("/api/auth/dev-login", json={"riot_id": "event_user#123", "region": "NA"})
    assert login_res.status_code == 200
    
    user = db.query(User).filter(User.riot_id == "event_user#123").first()
    assert user is not None
    
    # Post event as logged-in user
    res = client.post("/api/events/", json={
        "name": "click_button",
        "props": {"button_id": "cta"},
        "anon_id": "anon_logged_in_001"
    })
    assert res.status_code == 200
    
    event = db.query(Event).filter(Event.anon_id == "anon_logged_in_001").order_by(Event.id.desc()).first()
    assert event is not None
    assert event.user_id == user.id
    db.close()
