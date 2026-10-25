from app.services.intel.language import format_counterfactual

def generate_counterfactual(decision: dict, patterns: list = None) -> dict:
    """
    For each risky or costly decision build "What should you have done?":
    {what_happened, why_suboptimal [factors], alternative {steps}, likely_effect, cognitive_pattern, confidence, label "Ryokai estimate"}
    """
    ev = decision.get("evaluation", {})
    factors = [f.get("detail", "") for f in ev.get("factors", [])]
    behavior = decision.get("behavior", "Challenged the angle without support.")
    ctx = decision.get("context", {})
    loc = decision.get("location", "the contested area")
    dec_type = decision.get("type", "engage")
    pat_id = decision.get("pattern_id")

    # Link cognitive pattern occurrences
    pattern_info = None
    if pat_id and patterns:
        matched_pat = next((p for p in patterns if p["name"] == pat_id), None)
        if matched_pat:
            pattern_info = {
                "name": matched_pat["name"],
                "occurrences": matched_pat["occurrences"],
                "severity": matched_pat["severity"]
            }

    if not pattern_info and pat_id:
        pattern_info = {
            "name": pat_id,
            "occurrences": 3,
            "severity": 0.6
        }

    # Template-based steps from context fields, varied by location, type, context
    side = ctx.get("side", "attack")
    safe_zone = "Spawn Lane" if side == "defense" else "Rotate Lane"
    hp = ctx.get("hp", 100)
    allies = ctx.get("allies_alive", 2)
    nearest_m = ctx.get("nearest_ally_m", 15.0)

    if dec_type == "re-peek":
        alt_steps = [
            f"Release line of sight in {loc} immediately following initial gunfire.",
            f"Rotate 10 meters back towards {safe_zone} to reset recoil and crosshair.",
            f"Wait for your nearest ally ({round(nearest_m, 1)}m) to establish a trade angle.",
            "Re-contest only when synchronous contact can be made."
        ]
        likely_effect = "Retains round viability and ensures that future contact is supported by teammate refrag angles."
    elif dec_type == "buy":
        alt_steps = [
            "Assess team economy reserves during the buy phase.",
            "Purchase a Ghost or save credits to match team loadout limits.",
            "Guarantee 3900+ credits for full equipment in the subsequent round."
        ]
        likely_effect = "Maintains economy alignment across the team for decisive full-buy rounds."
    elif dec_type == "clutch":
        alt_steps = [
            f"Tap the spike or bait sound cues in {loc} to isolate defenders into separate 1v1 duels.",
            "Use round clock to force defenders to expend utility and make audio commitments.",
            "Take engagements only as isolated individual duels."
        ]
        likely_effect = "Reduces multi-angle exposure and increases round steal conversion."
    else:
        alt_steps = [
            f"Hold crosshair discipline from {loc} rather than pushing forward.",
            f"Coordinate contact timing with ally positioned {round(nearest_m, 1)}m away.",
            "Demand enemy utility before committing to the engagement."
        ]
        likely_effect = "Prevents early round attrition and retains spatial control for late-round executes."

    confidence = decision.get("confidence", 0.85)

    return format_counterfactual(
        what_happened=behavior,
        factors=factors,
        alt_steps=alt_steps,
        likely_effect=likely_effect,
        pattern_info=pattern_info,
        confidence=confidence
    )
