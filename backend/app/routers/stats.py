from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, PlayerMatch, Match
import json
from collections import Counter

router = APIRouter()

@router.get("/overview")
def get_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pms = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id).all()
    if not pms:
        return {
            "total_matches": 0,
            "kd": 0.0,
            "win_rate": 0,
            "acs": 0,
            "hs_percent": 0,
            "best_agent": "Unknown",
            "best_map": "Unknown",
            "trends": {"acs": [0]}
        }
    
    kills = 0
    deaths = 0
    wins = 0
    total_acs = 0
    total_hs = 0
    acs_trend = []
    agents = []
    map_wins = Counter()
    map_totals = Counter()

    for pm in pms:
        stats = json.loads(pm.stats_json) if pm.stats_json else {}
        k = stats.get("kills", 0)
        d = stats.get("deaths", 0)
        acs = stats.get("acs", 200)
        hs = stats.get("hs_percent", 20)

        kills += k
        deaths += d
        total_acs += acs
        total_hs += hs
        acs_trend.append(acs)

        if pm.agent:
            agents.append(pm.agent)

        if pm.result == "victory":
            wins += 1

        match = db.query(Match).filter(Match.id == pm.match_id).first()
        if match and match.map:
            map_totals[match.map] += 1
            if pm.result == "victory":
                map_wins[match.map] += 1

    total_matches = len(pms)
    best_agent = Counter(agents).most_common(1)[0][0] if agents else "Unknown"

    best_map = "Ascent"
    if map_totals:
        # Map with highest win rate, tie break by most played
        best_map = max(map_totals.keys(), key=lambda m: (map_wins[m] / map_totals[m], map_totals[m]))

    return {
        "total_matches": total_matches,
        "kd": round(kills / max(deaths, 1), 2),
        "win_rate": int(round((wins / total_matches) * 100)),
        "acs": int(round(total_acs / total_matches)),
        "hs_percent": int(round(total_hs / total_matches)),
        "best_agent": best_agent,
        "best_map": best_map,
        "trends": {"acs": acs_trend if acs_trend else [0]}
    }
