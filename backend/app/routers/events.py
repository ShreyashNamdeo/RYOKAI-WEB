from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Event
from app.schemas import EventRequest
from app.routers.auth import get_current_user
import json

router = APIRouter()

@router.post("/")
def track_event(req: EventRequest, request: Request, db: Session = Depends(get_db)):
    user_id = None
    try:
        user = get_current_user(request, db)
        user_id = user.id
    except Exception:
        user_id = None

    event = Event(
        user_id=user_id,
        anon_id=req.anon_id,
        name=req.name,
        props_json=json.dumps(req.props)
    )
    db.add(event)
    db.commit()
    return {"status": "ok"}
