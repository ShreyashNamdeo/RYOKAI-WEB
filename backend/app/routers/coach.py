import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User
from app.routers.intel import get_user_matches_and_decisions
from app.services.intel.patterns import analyze_patterns
from app.services.intel.coach import generate_weekly_plan

router = APIRouter()

@router.get("/plan")
def get_coach_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)
    patterns = analyze_patterns(matches_with_decs, window_size=10)
    recent_matches_tuples = [(m.id, json.loads(m.data_json) if m.data_json else {}) for m in matches[-5:]]
    return generate_weekly_plan(patterns, recent_matches_tuples)
