from datetime import datetime
import json
from sqlalchemy.orm import Session
from app.models import User, Match, PlayerMatch
from app.services.mock_riot import get_riot_client

def sync_user(user_id: int, db: Session):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return
    client = get_riot_client()
    account = client.get_account(user.riot_id)
    puuid = account.get("puuid")
    match_ids = client.get_match_ids(puuid, 25)
    for mid in match_ids:
        match = db.query(Match).filter(Match.riot_match_id == mid).first()
        m_data = client.get_match(mid)
        if not match:
            started_ts = m_data.get("started_at", 0)
            started_dt = datetime.utcfromtimestamp(started_ts) if started_ts else datetime.utcnow()
            match = Match(
                riot_match_id=mid,
                map=m_data.get("map", "Ascent"),
                mode=m_data.get("mode", "Competitive"),
                started_at=started_dt,
                data_json=json.dumps(m_data)
            )
            db.add(match)
            db.commit()
            db.refresh(match)
        
        pm = db.query(PlayerMatch).filter(PlayerMatch.user_id == user.id, PlayerMatch.match_id == match.id).first()
        if not pm:
            player_stats = m_data.get("player_stats", {"kills": 18, "deaths": 12, "assists": 4, "acs": 220, "hs_percent": 22})
            pm = PlayerMatch(
                user_id=user.id,
                match_id=match.id,
                agent=m_data.get("agent", "Jett"),
                result=m_data.get("result", "victory"),
                stats_json=json.dumps(player_stats)
            )
            db.add(pm)
            db.commit()

def trigger_sync(user_id: int, db: Session):
    sync_user(user_id, db)
    from app.services.intel.profile import compute_user_profile
    compute_user_profile(db, user_id)
