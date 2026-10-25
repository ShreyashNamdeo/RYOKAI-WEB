import json
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, AdSlot, AdStat
from app.config import settings

router = APIRouter()

@router.get("/slots")
def get_slots(page: str, request: Request, db: Session = Depends(get_db)):
    if not settings.ADS_ENABLED or page in ["login", "analysis"]:
        return []
        
    try:
        user = get_current_user(request, db)
        if user.plan == "pro":
            return []
    except Exception:
        user = None # Not logged in, show ads

    slots = db.query(AdSlot).filter(AdSlot.page == page, AdSlot.active == True).all()
    return [{"id": s.id, "position": s.position, "size": s.size, "html": s.html} for s in slots]

@router.post("/impression")
def track_impression(data: dict, db: Session = Depends(get_db)):
    slot_id = data.get("slot_id")
    if slot_id:
        stat = db.query(AdStat).filter(AdStat.slot_id == slot_id).first()
        if not stat:
            stat = AdStat(slot_id=slot_id, impressions=0, clicks=0)
            db.add(stat)
        stat.impressions += 1
        db.commit()
    return {"status": "ok"}

@router.post("/click")
def track_click(data: dict, db: Session = Depends(get_db)):
    slot_id = data.get("slot_id")
    if slot_id:
        stat = db.query(AdStat).filter(AdStat.slot_id == slot_id).first()
        if not stat:
            stat = AdStat(slot_id=slot_id, impressions=0, clicks=0)
            db.add(stat)
        stat.clicks += 1
        db.commit()
    return {"status": "ok"}
