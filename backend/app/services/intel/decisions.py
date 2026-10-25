import hashlib
from app.services.intel.language import format_recommendation

def extract_decisions_from_match(match_id: int, match_data: dict) -> list:
    """
    Extract decisions per round for the subject player from match_data rounds.
    Types: engage, re-peek, hold, rotate, buy, utility, trade, clutch, save.
    """
    decisions = []
    rounds = match_data.get("rounds", [])
    
    for r in rounds:
        round_no = r.get("round_no", 1)
        side = r.get("side", "attack")
        site = r.get("site", "A")
        score_before = r.get("score_before", {"player_team": 0, "enemy_team": 0})
        eco = r.get("economy", {}).get("player", {})
        credits_spent = eco.get("credits_spent", 0)
        buy_type = eco.get("buy_type", "full")
        loadout_tier = eco.get("loadout_tier", "full")

        sp = r.get("subject_player", {})
        util_used = sp.get("utility_used", 0)
        util_avail = sp.get("utility_available", 0)
        first_contact_ms = sp.get("first_contact_time_ms", 15000)
        repeek = sp.get("repeek_after_contact", False)
        pos = sp.get("position", "Mid")
        allies = sp.get("allies_alive", 4)
        enemies = sp.get("enemies_alive", 4)
        
        events = r.get("events", {})
        kills = events.get("kills", [])
        damage_events = events.get("damage_events", [])
        clutch_event = r.get("clutch")

        # Determine pressure
        is_clutch = clutch_event is not None
        p_score = score_before.get("player_team", 0)
        e_score = score_before.get("enemy_team", 0)
        is_match_point = (p_score >= 12 or e_score >= 12)
        is_loss_streak_eco = (e_score - p_score >= 3 and buy_type in ["eco", "force"])
        if is_clutch or is_match_point or is_loss_streak_eco:
            pressure = "high"
        elif abs(p_score - e_score) <= 1:
            pressure = "medium"
        else:
            pressure = "low"

        # 1. Buy Decision
        buy_dec_id = f"m{match_id}_r{round_no}_buy"
        seed = int(hashlib.md5(buy_dec_id.encode()).hexdigest(), 16) % 10000
        buy_factors = []
        buy_quality = 75
        buy_pattern = None

        if buy_type == "force" and credits_spent < 2500:
            buy_quality = 35
            buy_verdict = "costly"
            buy_factors.append({"label": "Low reserves", "effect": "against", "detail": f"Spent {credits_spent} credits on a force buy with thin reserves."})
            buy_rec = format_recommendation("save_credits", "economy_mismatch", "stabilizes_economy", {"credits_spent": credits_spent, "round_no": round_no}, seed)
            buy_pattern = "Unplanned force buys"
            buy_behavior = f"Forced an uncoordinated weapon purchase spending {credits_spent} credits."
        elif buy_type == "eco" and credits_spent > 3000:
            buy_quality = 40
            buy_verdict = "risky"
            buy_factors.append({"label": "Passive economy", "effect": "against", "detail": f"Held back resources despite {credits_spent} available."})
            buy_rec = format_recommendation("spend_credits", "economy_mismatch", "stabilizes_economy", {"credits_spent": credits_spent, "round_no": round_no}, seed)
            buy_pattern = "Unplanned force buys"
            buy_behavior = "Saved surplus credits during a viable buy round."
        else:
            buy_quality = 85
            buy_verdict = "good"
            buy_factors.append({"label": "Aligned loadout", "effect": "for", "detail": f"Matched team purchase cycle with a {buy_type} buy."})
            buy_rec = format_recommendation("spend_credits", "aligned_economy", "stabilizes_economy", {"credits_spent": credits_spent, "round_no": round_no}, seed)
            buy_behavior = f"Selected a standard {buy_type} loadout spending {credits_spent} credits."

        decisions.append({
            "id": buy_dec_id,
            "match_id": match_id,
            "round_no": round_no,
            "t_ms": 0,
            "type": "buy",
            "location": pos,
            "pressure": pressure,
            "context": {
                "hp": 100,
                "allies_alive": allies,
                "enemies_alive": enemies,
                "nearest_ally_m": 5.0,
                "utility_available": util_avail,
                "economy_tier": loadout_tier,
                "score_state": f"{p_score}-{e_score}",
                "side": side
            },
            "behavior": buy_behavior,
            "evaluation": {
                "quality": buy_quality,
                "verdict": buy_verdict,
                "factors": buy_factors
            },
            "recommendation": buy_rec,
            "pattern_id": buy_pattern,
            "confidence": 0.88,
            "data_quality": 0.95
        })

        # 2. Utility / Early Engagement Decision
        if util_used > 0:
            util_dec_id = f"m{match_id}_r{round_no}_util"
            u_seed = int(hashlib.md5(util_dec_id.encode()).hexdigest(), 16) % 10000
            u_factors = [{"label": "Space contested", "effect": "for", "detail": f"Expended {util_used} abilities around {pos}."}]
            u_quality = 78
            u_verdict = "good"
            u_rec = format_recommendation("use_utility", "dry_peek_available_util", "regains_control", {"location": pos, "utility_available": util_avail, "side": side}, u_seed)
            decisions.append({
                "id": util_dec_id,
                "match_id": match_id,
                "round_no": round_no,
                "t_ms": max(first_contact_ms - 2000, 1000),
                "type": "utility",
                "location": pos,
                "pressure": pressure,
                "context": {
                    "hp": 100,
                    "allies_alive": allies,
                    "enemies_alive": enemies,
                    "nearest_ally_m": 8.0,
                    "utility_available": util_avail,
                    "economy_tier": loadout_tier,
                    "score_state": f"{p_score}-{e_score}",
                    "side": side
                },
                "behavior": f"Used {util_used} utility ability charges to contest space in {pos}.",
                "evaluation": {
                    "quality": u_quality,
                    "verdict": u_verdict,
                    "factors": u_factors
                },
                "recommendation": u_rec,
                "pattern_id": None,
                "confidence": 0.85,
                "data_quality": 0.90
            })

        # 3. First Contact & Engage / Re-peek / Hold
        player_kills = [k for k in kills if k.get("killer") == "player"]
        player_deaths = [k for k in kills if k.get("victim") == "player"]
        player_died = len(player_deaths) > 0
        got_kill = len(player_kills) > 0

        # Calculate HP after events
        post_hp = 100
        nearest_m = 12.0
        if player_kills:
            nearest_m = player_kills[0].get("distance_to_nearest_ally_m", 12.0)
            post_hp = player_kills[0].get("killer_hp", 75)
        elif player_deaths:
            nearest_m = player_deaths[0].get("distance_to_nearest_ally_m", 15.0)
            post_hp = 0

        engage_dec_id = f"m{match_id}_r{round_no}_engage"
        e_seed = int(hashlib.md5(engage_dec_id.encode()).hexdigest(), 16) % 10000
        
        # Decide if this was an engage, re-peek, or hold
        if repeek:
            dec_type = "re-peek"
            if got_kill and not player_died:
                eq = 65
                ev = "risky"
                factors = [
                    {"label": "Aggressive repeek", "effect": "against", "detail": f"Re-challenged {pos} after initial contact."},
                    {"label": "Kill secured", "effect": "for", "detail": "Secured the frag despite unfavorable angle."}
                ]
                pat = "Over-commitment after first contact"
                rec = format_recommendation("fall_back", "low_hp_isolated", "preserves_life", {"location": pos, "hp": post_hp, "side": side, "nearest_ally_m": nearest_m, "round_no": round_no}, e_seed)
                beh = f"Re-peeked into {pos} immediately following initial contact."
            elif player_died:
                eq = 28
                ev = "costly"
                factors = [
                    {"label": "Eliminated on repeek", "effect": "against", "detail": f"Eliminated in {pos} while repeeking with nearest ally {nearest_m}m away."},
                    {"label": "No trade line", "effect": "against", "detail": "Teammates were unable to establish trade line."}
                ]
                pat = "Over-commitment after first contact"
                rec = format_recommendation("fall_back", "low_hp_isolated", "preserves_life", {"location": pos, "hp": post_hp, "side": side, "nearest_ally_m": nearest_m, "round_no": round_no}, e_seed)
                beh = f"Challenged the same angle in {pos} after contact and was eliminated."
            else:
                eq = 50
                ev = "risky"
                factors = [{"label": "Unnecessary repeek", "effect": "against", "detail": "Re-exposed to enemy crosshairs without tactical need."}]
                pat = "Over-commitment after first contact"
                rec = format_recommendation("fall_back", "unsupported_peek", "preserves_life", {"location": pos, "hp": post_hp, "side": side, "nearest_ally_m": nearest_m, "round_no": round_no}, e_seed)
                beh = f"Re-peeked {pos} without immediate ally cover."
        elif nearest_m > 20.0 and first_contact_ms < 12000:
            dec_type = "engage"
            if player_died:
                eq = 30
                ev = "costly"
                factors = [
                    {"label": "Early solo exposure", "effect": "against", "detail": f"Pushed {pos} alone at {first_contact_ms//1000}s with nearest ally {nearest_m}m away."}
                ]
                pat = "Early solo exposure"
                rec = format_recommendation("wait_for_trade", "unsupported_peek", "enables_trade", {"location": pos, "nearest_ally_m": nearest_m, "side": side}, e_seed)
                beh = f"Pushed forward into {pos} alone in the opening seconds of the round."
            else:
                eq = 55
                ev = "risky"
                factors = [{"label": "Solo angle contest", "effect": "against", "detail": f"Contested {pos} isolated from team assistance."}]
                pat = "Early solo exposure"
                rec = format_recommendation("wait_for_trade", "unsupported_peek", "enables_trade", {"location": pos, "nearest_ally_m": nearest_m, "side": side}, e_seed)
                beh = f"Contested {pos} ahead of team support lines."
        else:
            dec_type = "hold" if side == "defense" else "engage"
            if got_kill:
                eq = 88
                ev = "good"
                factors = [
                    {"label": "Controlled duel", "effect": "for", "detail": f"Held crosshair on {pos} and converted contact into an elimination."}
                ]
                pat = None
                rec = format_recommendation("play_time", "unfavorable_numbers", "regains_control", {"location": pos, "side": side, "allies_alive": allies, "enemies_alive": enemies}, e_seed)
                beh = f"Held an established angle in {pos} and converted initial contact."
            elif player_died:
                eq = 48
                ev = "risky"
                factors = [{"label": "Contested angle", "effect": "against", "detail": f"Lost opening engagement in {pos}."}]
                pat = "Repeating a failed angle" if round_no > 4 else None
                rec = format_recommendation("wait_for_trade", "unsupported_peek", "enables_trade", {"location": pos, "nearest_ally_m": nearest_m, "side": side}, e_seed)
                beh = f"Engaged opposing sightlines in {pos}."
            else:
                eq = 72
                ev = "good"
                factors = [{"label": "Tactical stance", "effect": "for", "detail": f"Positioned cleanly at {pos}."}]
                pat = None
                rec = format_recommendation("play_time", "unfavorable_numbers", "preserves_life", {"location": pos, "side": side}, e_seed)
                beh = f"Held defensive sightline at {pos} without taking unnecessary damage."

        decisions.append({
            "id": engage_dec_id,
            "match_id": match_id,
            "round_no": round_no,
            "t_ms": first_contact_ms,
            "type": dec_type,
            "location": pos,
            "pressure": pressure,
            "context": {
                "hp": post_hp if post_hp > 0 else 100,
                "allies_alive": allies,
                "enemies_alive": enemies,
                "nearest_ally_m": nearest_m,
                "utility_available": util_avail,
                "economy_tier": loadout_tier,
                "score_state": f"{p_score}-{e_score}",
                "side": side
            },
            "behavior": beh,
            "evaluation": {
                "quality": eq,
                "verdict": ev,
                "factors": factors
            },
            "recommendation": rec,
            "pattern_id": pat,
            "confidence": 0.82 if nearest_m is not None else 0.50,
            "data_quality": 0.90
        })

        # 4. Clutch situation
        if is_clutch:
            clutch_dec_id = f"m{match_id}_r{round_no}_clutch"
            c_seed = int(hashlib.md5(clutch_dec_id.encode()).hexdigest(), 16) % 10000
            won = clutch_event.get("won", False)
            c_quality = 85 if won else 42
            c_verdict = "good" if won else "risky"
            c_factors = [
                {"label": "1vN duel", "effect": "for" if won else "against", "detail": f"Navigated {clutch_event.get('clutch_type', '1v2')} clutch with {'victory' if won else 'defeat'}."}
            ]
            c_rec = format_recommendation("play_time", "unfavorable_numbers", "regains_control", {"location": pos, "side": side, "allies_alive": 1, "enemies_alive": 2}, c_seed)
            decisions.append({
                "id": clutch_dec_id,
                "match_id": match_id,
                "round_no": round_no,
                "t_ms": 70000,
                "type": "clutch",
                "location": pos,
                "pressure": "high",
                "context": {
                    "hp": post_hp if post_hp > 0 else 60,
                    "allies_alive": 1,
                    "enemies_alive": 2,
                    "nearest_ally_m": 0.0,
                    "utility_available": util_avail,
                    "economy_tier": loadout_tier,
                    "score_state": f"{p_score}-{e_score}",
                    "side": side
                },
                "behavior": f"Navigated a {clutch_event.get('clutch_type', '1v2')} situation as the final survivor.",
                "evaluation": {
                    "quality": c_quality,
                    "verdict": c_verdict,
                    "factors": c_factors
                },
                "recommendation": c_rec,
                "pattern_id": None if won else "Late-round rush under pressure",
                "confidence": 0.86,
                "data_quality": 0.92
            })

    return decisions

def evaluate_decision_safe(decision: dict) -> dict:
    """Ensure transparent rules handle null context fields gracefully without crashing, lowering confidence."""
    ctx = decision.get("context", {})
    confidence = decision.get("confidence", 0.85)
    
    missing_fields = 0
    for field in ["hp", "allies_alive", "enemies_alive", "nearest_ally_m", "utility_available", "economy_tier", "score_state", "side"]:
        if ctx.get(field) is None:
            missing_fields += 1

    if missing_fields > 0:
        confidence = max(0.2, confidence - (missing_fields * 0.12))
        decision["confidence"] = round(confidence, 2)
        decision["data_quality"] = max(0.3, decision.get("data_quality", 0.9) - (missing_fields * 0.15))

    return decision
