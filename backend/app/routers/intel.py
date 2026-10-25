import json
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, Match, PlayerMatch, UserProfile, Drill
from app.services.intel.decisions import extract_decisions_from_match
from app.services.intel.scoring import score_intelligence
from app.services.intel.patterns import analyze_patterns
from app.services.intel.profile import compute_user_profile
from app.services.intel.counterfactual import generate_counterfactual
from app.services.intel.coach import generate_weekly_plan
from app.services.intel.training import get_drills_for_patterns

router = APIRouter()

def get_user_matches_and_decisions(db: Session, user_id: int):
    pms = db.query(PlayerMatch).filter(PlayerMatch.user_id == user_id).all()
    match_ids = [pm.match_id for pm in pms]
    matches = db.query(Match).filter(Match.id.in_(match_ids)).order_by(Match.started_at.asc()).all()

    matches_data = []
    matches_with_decs = []
    all_decisions = []

    for m in matches:
        m_dict = json.loads(m.data_json) if m.data_json else {}
        matches_data.append(m_dict)
        decs = extract_decisions_from_match(m.id, m_dict)
        matches_with_decs.append((m.id, decs))
        all_decisions.extend(decs)

    return matches, matches_data, matches_with_decs, all_decisions

@router.get("/overview")
def get_intel_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)

    # 1. Scoring & Dimensions
    scoring_result = score_intelligence(all_decisions, matches_data)

    # 2. Patterns
    patterns = analyze_patterns(matches_with_decs, window_size=10)
    top_pattern = patterns[0] if patterns else None

    # 3. Fingerprint
    prof = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not prof:
        prof = compute_user_profile(db, user.id)

    fingerprint = {
        "vector": json.loads(prof.vector_json) if prof else {},
        "archetype": prof.archetype if prof else "Adaptive lurker",
        "summary": prof.summary if prof else ""
    }

    # 4. DI Trend over matches
    di_trend = []
    for m_id, decs in matches_with_decs:
        if decs:
            m_di = int(round(sum(d["evaluation"]["quality"] for d in decs) / len(decs)))
        else:
            m_di = 50
        di_trend.append(m_di)

    if not di_trend:
        di_trend = [scoring_result["overall_di"]]

    return {
        "overall_di": scoring_result["overall_di"],
        "dimensions": scoring_result["dimensions"],
        "strengths": scoring_result["strengths"],
        "weaknesses": scoring_result["weaknesses"],
        "top_pattern": top_pattern,
        "fingerprint": fingerprint,
        "adaptation": scoring_result["adaptation"],
        "pressure": scoring_result["pressure"],
        "di_trend": di_trend,
        "basis_counts": {
            "decisions": scoring_result["sample_size"],
            "matches": len(matches)
        }
    }

@router.get("/matches")
def get_intel_matches(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)

    results = []
    for m in matches:
        m_dict = json.loads(m.data_json) if m.data_json else {}
        decs = extract_decisions_from_match(m.id, m_dict)
        if decs:
            di_score = int(round(sum(d["evaluation"]["quality"] for d in decs) / len(decs)))
            # Standout moment
            best_dec = max(decs, key=lambda d: d["evaluation"]["quality"])
            standout = f"Round {best_dec['round_no']}: {best_dec['behavior']}"
        else:
            di_score = 50
            standout = "Standard round performance."

        results.append({
            "id": m.id,
            "riot_match_id": m.riot_match_id,
            "map": m.map,
            "mode": m.mode,
            "started_at": m.started_at.isoformat() if m.started_at else None,
            "di_score": di_score,
            "standout_moment": standout
        })

    return results

@router.get("/match/{match_id}")
def get_intel_match_detail(match_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    m_dict = json.loads(match.data_json) if match.data_json else {}
    decs = extract_decisions_from_match(match.id, m_dict)
    
    scoring_result = score_intelligence(decs, [m_dict])
    patterns = analyze_patterns([(match.id, decs)], window_size=1)

    # Group decisions by round
    rounds_dict = {}
    for d in decs:
        rn = d["round_no"]
        if rn not in rounds_dict:
            rounds_dict[rn] = []
        
        # Add counterfactual for risky/costly decisions
        d_copy = dict(d)
        if d["evaluation"]["verdict"] in ["risky", "costly"]:
            d_copy["counterfactual"] = generate_counterfactual(d, patterns)
        rounds_dict[rn].append(d_copy)

    rounds_list = [{"round_no": rn, "decisions": rounds_dict[rn]} for rn in sorted(rounds_dict.keys())]

    # Top 5 key moments (lowest quality + highest quality)
    sorted_moments = sorted(decs, key=lambda d: (d["evaluation"]["verdict"] == "good", -abs(d["evaluation"]["quality"] - 50)))
    top_5_moments = sorted_moments[:5]

    return {
        "match_id": match.id,
        "map": match.map,
        "pipeline_version": "t1-0.2",
        "di_score": scoring_result["overall_di"],
        "dimensions": scoring_result["dimensions"],
        "rounds": rounds_list,
        "top_moments": top_5_moments,
        "patterns": patterns
    }

@router.get("/patterns")
def get_intel_patterns(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)
    return analyze_patterns(matches_with_decs, window_size=10)

@router.get("/profile")
def get_intel_profile(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prof = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not prof:
        prof = compute_user_profile(db, user.id)

    matches, matches_data, matches_with_decs, all_decisions = get_user_matches_and_decisions(db, user.id)
    scoring_result = score_intelligence(all_decisions, matches_data)

    return {
        "archetype": prof.archetype,
        "vector": json.loads(prof.vector_json),
        "summary": prof.summary,
        "adaptation": scoring_result["adaptation"],
        "pressure": scoring_result["pressure"],
        "updated_at": prof.updated_at.isoformat() if prof.updated_at else None
    }

@router.get("/hesitation")
def get_intel_hesitation():
    return {
        "available": False,
        "requires": "VOD analysis"
    }
