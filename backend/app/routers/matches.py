from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, Match, PlayerMatch
import json

router = APIRouter()

@router.get("/")
def list_matches(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pms = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id).all()
    results = []
    for pm in pms:
        match = db.query(Match).filter(Match.id == pm.match_id).first()
        if match:
            results.append({
                "id": match.id,
                "riot_match_id": match.riot_match_id,
                "map": match.map,
                "mode": match.mode,
                "started_at": match.started_at,
                "agent": pm.agent,
                "result": pm.result
            })
    return results

@router.get("/{match_id}")
def get_match(match_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pm = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id, PlayerMatch.match_id == match_id).first()
    if not pm:
        raise HTTPException(status_code=404, detail="Match not found")
    match = db.query(Match).filter(Match.id == match_id).first()
    return {
        "id": match.id,
        "riot_match_id": match.riot_match_id,
        "map": match.map,
        "mode": match.mode,
        "started_at": match.started_at,
        "data": json.loads(match.data_json),
        "agent": pm.agent,
        "result": pm.result,
        "stats": json.loads(pm.stats_json) if pm.stats_json else {}
    }
