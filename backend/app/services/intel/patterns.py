from collections import defaultdict

PATTERN_DEFINITIONS = [
    {
        "id": "pat_overcommit",
        "name": "Over-commitment after first contact",
        "description": "Re-peeking contested sightlines after initial contact instead of falling back or waiting for trade support.",
        "trigger_pattern_id": "Over-commitment after first contact"
    },
    {
        "id": "pat_failed_trade",
        "name": "Failed trade support",
        "description": "Engaging opponents with team trade distance exceeding 15 meters, rendering refrags impossible.",
        "trigger_pattern_id": "Failed trade support"
    },
    {
        "id": "pat_force_buys",
        "name": "Unplanned force buys",
        "description": "Spending down reserves when the squad lacks sufficient capital for a coordinated full buy.",
        "trigger_pattern_id": "Unplanned force buys"
    },
    {
        "id": "pat_solo_exposure",
        "name": "Early solo exposure",
        "description": "Challenging opening duels deep in lanes prior to team setup or utility deployment.",
        "trigger_pattern_id": "Early solo exposure"
    },
    {
        "id": "pat_late_rush",
        "name": "Late-round rush under pressure",
        "description": "Hastening into unfavorable crossfires when low on round clock or down in clutch situations.",
        "trigger_pattern_id": "Late-round rush under pressure"
    },
    {
        "id": "pat_repeating_angle",
        "name": "Repeating a failed angle",
        "description": "Returning to contested angles where previous rounds resulted in opening eliminations.",
        "trigger_pattern_id": "Repeating a failed angle"
    }
]

def analyze_patterns(matches_with_decisions: list, window_size: int = 10) -> list:
    """
    Recurring mistakes across the last N matches.
    Returns: {id, name, description, occurrences, matches_affected, window_matches, severity 0-1, trend improving|steady|worsening, example_decision_ids}
    """
    recent_matches = matches_with_decisions[-window_size:] if len(matches_with_decisions) > window_size else matches_with_decisions
    window_matches = len(recent_matches)
    if window_matches == 0:
        return []

    half_window = window_matches // 2

    # Map pattern name to occurrences per match
    pattern_records = defaultdict(lambda: {"occurrences": 0, "matches": set(), "first_half": 0, "second_half": 0, "example_ids": []})

    for m_idx, (m_id, decs) in enumerate(recent_matches):
        is_first_half = (m_idx < half_window)
        for d in decs:
            pat_id = d.get("pattern_id")
            if pat_id:
                rec = pattern_records[pat_id]
                rec["occurrences"] += 1
                rec["matches"].add(m_id)
                rec["example_ids"].append(d["id"])
                if is_first_half:
                    rec["first_half"] += 1
                else:
                    rec["second_half"] += 1

    results = []
    for p_def in PATTERN_DEFINITIONS:
        pat_key = p_def["trigger_pattern_id"]
        rec = pattern_records.get(pat_key)
        if not rec or rec["occurrences"] == 0:
            continue

        occ = rec["occurrences"]
        matches_affected = len(rec["matches"])
        
        # Trend
        fh = rec["first_half"]
        sh = rec["second_half"]
        if sh < fh:
            trend = "improving"
        elif sh > fh:
            trend = "worsening"
        else:
            trend = "steady"

        # Severity 0.0 to 1.0 based on frequency across window
        severity = round(min(1.0, max(0.1, (occ / max(1, window_matches * 1.5)))), 2)

        results.append({
            "id": p_def["id"],
            "name": p_def["name"],
            "description": p_def["description"],
            "occurrences": occ,
            "matches_affected": matches_affected,
            "window_matches": window_matches,
            "severity": severity,
            "trend": trend,
            "example_decision_ids": rec["example_ids"][:5]
        })

    # Sort by severity descending
    results.sort(key=lambda x: x["severity"], reverse=True)
    return results
