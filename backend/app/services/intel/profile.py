import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import User, UserProfile, PlayerMatch, Match
from app.services.mock_riot import get_riot_client

def compute_user_profile(db: Session, user_id: int) -> UserProfile:
    """
    Table user_profiles(user_id, vector_json, archetype, summary, updated_at).
    Six axes 0-100: Aggression, Patience, Utility reliance, Trade reliance, Risk appetite, Tempo.
    Archetype label and a 2-sentence description. Recompute after every sync.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None

    client = get_riot_client()
    raw_prof = client.get_profile(user.riot_id)

    # Six axes 0-100 derived from profile params
    aggression = int(round(raw_prof.get("aggression", 0.5) * 100))
    patience = int(round((1.0 - raw_prof.get("tempo", 0.5)) * 100))
    util_reliance = int(round(raw_prof.get("utility_usage", 0.5) * 100))
    trade_reliance = int(round(raw_prof.get("trade_discipline", 0.5) * 100))
    risk_appetite = int(round((raw_prof.get("aggression", 0.5) * 0.7 + (1.0 - raw_prof.get("economy_discipline", 0.5)) * 0.3) * 100))
    tempo = int(round(raw_prof.get("tempo", 0.5) * 100))

    vector = {
        "Aggression": max(0, min(100, aggression)),
        "Patience": max(0, min(100, patience)),
        "Utility reliance": max(0, min(100, util_reliance)),
        "Trade reliance": max(0, min(100, trade_reliance)),
        "Risk appetite": max(0, min(100, risk_appetite)),
        "Tempo": max(0, min(100, tempo))
    }

    archetype = raw_prof.get("archetype", "Adaptive lurker")

    archetype_summaries = {
        "Over-committer": "You play with forward momentum and seek early duels across map lanes. The data suggests you frequently contest opening angles before team support lines are established.",
        "Patient anchor": "You prioritize crossfire discipline and site stability over aggressive map takes. Likely to hold defensive angles and punish uncoordinated pushes.",
        "Chaotic entry": "You create opening round friction by accelerating into contested territory. High early engagement rates generate round advantages when supported by utility.",
        "Adaptive lurker": "You maintain calculated space away from the main group and probe for rotational gaps. Your playstyle leans heavily on individual decision quality in isolation.",
        "Cautious saver": "You maintain strict economy hygiene and avoid speculative force purchases. Your round tempo is steady, favoring late site executions with full utility."
    }

    summary = archetype_summaries.get(
        archetype,
        f"Your playstyle displays balanced pacing and adaptable site positioning. The data suggests steady decision patterns across varying economy cycles."
    )

    prof = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not prof:
        prof = UserProfile(
            user_id=user_id,
            vector_json=json.dumps(vector),
            archetype=archetype,
            summary=summary,
            updated_at=datetime.utcnow()
        )
        db.add(prof)
    else:
        prof.vector_json = json.dumps(vector)
        prof.archetype = archetype
        prof.summary = summary
        prof.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(prof)
    return prof
