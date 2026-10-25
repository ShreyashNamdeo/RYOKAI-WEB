from collections import defaultdict

DIMENSION_WEIGHTS = {
    "Decisiveness": 0.18,
    "Risk Management": 0.22,
    "Adaptation": 0.16,
    "Discipline": 0.18,
    "Composure": 0.14,
    "Team Coordination": 0.12
}

assert abs(sum(DIMENSION_WEIGHTS.values()) - 1.0) < 1e-6, "Weights must sum to 1"

def calculate_adaptation_index(matches: list) -> dict:
    """
    Adaptation Index: after the player dies to the same cause (same location and type)
    twice in a match, measure whether later behaviour in that match changes.
    Score 0-100 with the evidence count.
    """
    total_incidents = 0
    adapted_count = 0

    for m in matches:
        rounds = m.get("rounds", [])
        death_causes = defaultdict(list)
        
        for r in rounds:
            round_no = r.get("round_no", 1)
            sp = r.get("subject_player", {})
            pos = sp.get("position", "Mid")
            repeek = sp.get("repeek_after_contact", False)
            events = r.get("events", {})
            player_died = any(k.get("victim") == "player" for k in events.get("kills", []))
            
            if player_died:
                cause_key = (pos, "repeek" if repeek else "contact")
                death_causes[cause_key].append(round_no)

        for cause_key, round_nos in death_causes.items():
            if len(round_nos) >= 2:
                total_incidents += 1
                second_round = round_nos[1]
                # Check later rounds for adaptation: did the player stop dying at this spot or stop repeeking?
                pos, cause_type = cause_key
                subsequent_deaths = [rn for rn in round_nos if rn > second_round]
                if len(subsequent_deaths) == 0:
                    adapted_count += 1

    if total_incidents == 0:
        return {"score": 68, "evidence_count": 0}

    score = int(round((adapted_count / total_incidents) * 100))
    return {
        "score": max(25, min(95, score)),
        "evidence_count": total_incidents
    }

def calculate_pressure_performance(all_decisions: list) -> dict:
    """
    Pressure Performance: average decision quality in high-pressure rounds
    (clutch, match point, loss streak with low economy) versus normal rounds, plus the gap.
    """
    high_q = [d["evaluation"]["quality"] for d in all_decisions if d.get("pressure") == "high"]
    normal_q = [d["evaluation"]["quality"] for d in all_decisions if d.get("pressure") != "high"]

    high_avg = round(sum(high_q) / len(high_q), 1) if high_q else 65.0
    normal_avg = round(sum(normal_q) / len(normal_q), 1) if normal_q else 70.0
    gap = round(high_avg - normal_avg, 1)

    return {
        "high_pressure_avg": high_avg,
        "normal_pressure_avg": normal_avg,
        "gap": gap
    }

def score_intelligence(all_decisions: list, matches_data: list = None) -> dict:
    """
    Calculate six dimensions (0-100) and overall Decision Intelligence (weighted mean).
    """
    if not all_decisions:
        return {
            "overall_di": 50,
            "dimensions": {k: 50 for k in DIMENSION_WEIGHTS},
            "sample_size": 0,
            "confidence": 0.5,
            "strengths": ["Baseline patience", "Standard economy"],
            "weaknesses": ["Small sample size", "Early exposure"],
            "adaptation": {"score": 50, "evidence_count": 0},
            "pressure": {"high_pressure_avg": 50.0, "normal_pressure_avg": 50.0, "gap": 0.0}
        }

    sample_size = len(all_decisions)
    mean_quality = sum(d["evaluation"]["quality"] for d in all_decisions) / sample_size
    conf_avg = sum(d.get("confidence", 0.8) for d in all_decisions) / sample_size

    # Categorize decisions for dimension scoring
    buys = [d["evaluation"]["quality"] for d in all_decisions if d["type"] == "buy"]
    repeeks = [d["evaluation"]["quality"] for d in all_decisions if d["type"] == "re-peek"]
    engages = [d["evaluation"]["quality"] for d in all_decisions if d["type"] in ["engage", "hold"]]
    clutches = [d["evaluation"]["quality"] for d in all_decisions if d["type"] == "clutch"]
    utils = [d["evaluation"]["quality"] for d in all_decisions if d["type"] == "utility"]

    discipline_score = round(sum(buys) / len(buys)) if buys else int(mean_quality)
    risk_mgmt = round(sum(repeeks) / len(repeeks)) if repeeks else int(mean_quality * 0.95)
    decisiveness = round(sum(engages) / len(engages)) if engages else int(mean_quality)
    composure = round(sum(clutches) / len(clutches)) if clutches else int(mean_quality * 0.9)
    team_coord = round(sum(utils) / len(utils)) if utils else int(mean_quality)

    adapt_info = calculate_adaptation_index(matches_data or [])
    adaptation_score = adapt_info["score"]

    dimensions = {
        "Decisiveness": max(0, min(100, decisiveness)),
        "Risk Management": max(0, min(100, risk_mgmt)),
        "Adaptation": max(0, min(100, adaptation_score)),
        "Discipline": max(0, min(100, discipline_score)),
        "Composure": max(0, min(100, composure)),
        "Team Coordination": max(0, min(100, team_coord))
    }

    overall_di = int(round(sum(dimensions[k] * DIMENSION_WEIGHTS[k] for k in DIMENSION_WEIGHTS)))
    overall_di = max(0, min(100, overall_di))

    # Top 2 strengths and top 2 weaknesses
    sorted_dims = sorted(dimensions.items(), key=lambda x: x[1], reverse=True)
    strengths = [f"{sorted_dims[0][0]} ({sorted_dims[0][1]})", f"{sorted_dims[1][0]} ({sorted_dims[1][1]})"]
    weaknesses = [f"{sorted_dims[-1][0]} ({sorted_dims[-1][1]})", f"{sorted_dims[-2][0]} ({sorted_dims[-2][1]})"]

    pressure_info = calculate_pressure_performance(all_decisions)

    return {
        "overall_di": overall_di,
        "dimensions": dimensions,
        "sample_size": sample_size,
        "confidence": round(conf_avg, 2),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "adaptation": adapt_info,
        "pressure": pressure_info
    }
