from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, Drill
from app.routers.intel import get_user_matches_and_decisions
from app.services.intel.patterns import analyze_patterns
from app.services.intel.training import get_drills_for_patterns, DRILL_CATALOG

router = APIRouter()

@router.get("/drills")
def get_training_drills(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)
    patterns = analyze_patterns(matches_with_decs, window_size=10)
    user_drills = db.query(Drill).filter(Drill.user_id == user.id).all()
    return get_drills_for_patterns(patterns, user_drills)

@router.post("/drills/{drill_id}/start")
def start_training_drill(drill_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Validate drill exists in catalog
    catalog_drill = next((d for d in DRILL_CATALOG if d["id"] == drill_id), None)
    if not catalog_drill:
        raise HTTPException(status_code=404, detail="Drill not found")

    drill_record = db.query(Drill).filter(Drill.user_id == user.id, Drill.drill_id == drill_id).first()
    if not drill_record:
        drill_record = Drill(
            user_id=user.id,
            drill_id=drill_id,
            status="active",
            started_at=datetime.utcnow()
        )
        db.add(drill_record)
    else:
        drill_record.status = "active"
        drill_record.started_at = datetime.utcnow()

    db.commit()
    db.refresh(drill_record)
    return {"message": "Drill started", "drill_id": drill_id, "status": drill_record.status}
