import pytest
from app.models import AdSlot, AdStat
from app.main import app
from app.db import SessionLocal, Base, engine
from fastapi.testclient import TestClient

client = TestClient(app)

def test_ad_tracking():
    Base.metadata.create_all(bind=engine)
    db_session = SessionLocal()
    
    slot = AdSlot(page="home", position="top", size="728x90", html="<p>Ad</p>", active=True)
    db_session.add(slot)
    db_session.commit()
    
    # Impression
    res = client.post("/api/ads/impression", json={"slot_id": slot.id})
    assert res.status_code == 200
    stat = db_session.query(AdStat).filter(AdStat.slot_id == slot.id).first()
    assert stat is not None
    assert stat.impressions == 1
    assert stat.clicks == 0
    
    # Click
    res = client.post("/api/ads/click", json={"slot_id": slot.id})
    assert res.status_code == 200
    
    db_session.refresh(stat)
    assert stat.impressions == 1
    assert stat.clicks == 1
