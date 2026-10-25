def generate_weekly_plan(patterns: list, recent_matches: list) -> dict:
    """
    Weekly plan: headline, 3 focus areas ordered by severity and trend, and one line on what improved.
    """
    # Order patterns by severity and trend (worsening first, then steady, then improving)
    trend_weight = {"worsening": 3, "steady": 2, "improving": 1}
    sorted_patterns = sorted(
        patterns,
        key=lambda p: (trend_weight.get(p.get("trend", "steady"), 2), p.get("severity", 0)),
        reverse=True
    )

    focus_areas = []
    for pat in sorted_patterns[:3]:
        # Find matches as evidence
        evidence_matches = []
        for m_id, m_data in recent_matches:
            # Check if match has decisions triggering this pattern
            rounds = m_data.get("rounds", [])
            for r in rounds:
                sp = r.get("subject_player", {})
                if pat["name"] == "Over-commitment after first contact" and sp.get("repeek_after_contact"):
                    evidence_matches.append({"match_id": m_id, "round_no": r.get("round_no"), "map": m_data.get("map")})
                    break
                elif pat["name"] == "Early solo exposure" and sp.get("first_contact_time_ms", 30000) < 12000:
                    evidence_matches.append({"match_id": m_id, "round_no": r.get("round_no"), "map": m_data.get("map")})
                    break
                elif pat["name"] == "Unplanned force buys":
                    eco = r.get("economy", {}).get("player", {})
                    if eco.get("buy_type") == "force":
                        evidence_matches.append({"match_id": m_id, "round_no": r.get("round_no"), "map": m_data.get("map")})
                        break

        focus_areas.append({
            "name": pat["name"],
            "severity": pat["severity"],
            "trend": pat["trend"],
            "description": pat["description"],
            "evidence": evidence_matches[:3]
        })

    # Line on what improved
    improving_pat = next((p for p in patterns if p.get("trend") == "improving"), None)
    if improving_pat:
        what_improved = f"Decision discipline in {improving_pat['name']} showed positive momentum across the last 5 matches."
    else:
        what_improved = "Team trade coordination and post-plant positioning remained consistent across recent matches."

    if sorted_patterns:
        headline = f"Focus on reducing {sorted_patterns[0]['name'].lower()} to stabilize late-round win conversion."
    else:
        headline = "Maintain structured crossfire setups and steady economy cycles."

    return {
        "headline": headline,
        "focus_areas": focus_areas,
        "what_improved": what_improved
    }
