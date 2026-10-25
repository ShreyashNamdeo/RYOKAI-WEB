import random
import hashlib

# Variation pools for coaching phrases
ACTION_VARIATIONS = {
    "fall_back": [
        "Fall back to {anchor_point} immediately after contact in round {round_no}.",
        "Disengage towards {anchor_point} rather than holding ground.",
        "Break line of sight and retreat towards {anchor_point}.",
        "Yield {location} and regroup near {anchor_point}.",
        "Concede forward space in {location} to preserve HP for retake.",
        "Relocate from {location} to an off-angle near {anchor_point}."
    ],
    "wait_for_trade": [
        "Wait for your teammate at {ally_dist}m to make contact before peeking {location}.",
        "Hold your crosshair and sync your peek with your nearest ally.",
        "Delay your peek until your ally closes the {ally_dist}m distance.",
        "Anchor your angle and let your teammate initiate the contact.",
        "Hold position in {location} until teammate trade line is established.",
        "Coordinate duel timing with ally {ally_dist}m away before swinging."
    ],
    "save_credits": [
        "Save credits this round to guarantee a full rifle buy next round.",
        "Conserve credits with an eco buy to align with team resources.",
        "Opt for a light purchase to protect your economy for round {next_round}.",
        "Hold off on high-cost gear until team credits stabilize.",
        "Pass on high-tier weapons to accumulate credits for the squad.",
        "Limit spending to a sidearm and save remaining credits for round {next_round}."
    ],
    "spend_credits": [
        "Invest your remaining credits to match your team's buy level.",
        "Purchase full armor and rifle while team funds permit an attack.",
        "Upgrade your loadout to maximize round win probability.",
        "Match team loadout tier by spending available reserves.",
        "Equip full shields and rifle to contest contested sightlines.",
        "Commit available credits to establish equal firearm parity."
    ],
    "regroup": [
        "Regroup with your remaining squad members before challenging.",
        "Consolidate your position alongside surviving teammates.",
        "Avoid solo duels and consolidate with the team at {anchor_point}.",
        "Re-establish crossfire support with your remaining ally.",
        "Anchor behind cover and regroup with your squad near {anchor_point}.",
        "Wait for teammates to close down distance before taking the duel."
    ],
    "play_time": [
        "Play the clock and force enemies to check multiple angles.",
        "Delay contact to run down round time under pressure.",
        "Use distance and time rather than taking an isolated duel.",
        "Hold a passive angle to force attackers to burn utility and time.",
        "Maintain spacing and waste precious opponent time.",
        "Deny attackers clear information while the clock expires."
    ],
    "use_utility": [
        "Deploy utility before contesting {location} to disrupt enemy crosshairs.",
        "Use available abilities to clear {location} safely before peeking.",
        "Rely on your utility kit to contest space rather than dry-peeking.",
        "Flash or smoke {location} prior to initiating the engagement.",
        "Expend an ability into {location} to flush out stationary defenders.",
        "Set up an ability smoke or flash to create a favorable duel in {location}."
    ]
}

WHY_VARIATIONS = {
    "aligned_economy": [
        "Your purchase of {credits} credits perfectly synchronizes with the squad's current buy cycle.",
        "Equipping for round {round_no} ensures firearm parity without risking upcoming round reserves.",
        "Maintaining buy discipline here preserves resource balance across the lineup.",
        "Spending {credits} credits aligns your firepower with teammate loadout tiers.",
        "Coordinating gear investment in round {round_no} maximizes team duel conversion.",
        "Full loadout alignment gives your team optimal odds in opening encounters."
    ],
    "low_hp_isolated": [
        "With {hp} HP and no ally within {ally_dist}m, re-engaging yields low survival odds.",
        "At {hp} HP, continuing the duel without support heavily favors the opponent.",
        "Low health of {hp} HP with nearest help {ally_dist}m away makes trading impossible.",
        "Your {hp} HP leaves zero margin for error without a nearby trade partner.",
        "Re-challenging with only {hp} HP without teammate crossfire is statistically unfavorable.",
        "Remaining in the fight at {hp} HP without support surrenders player advantage."
    ],
    "unsupported_peek": [
        "Your nearest teammate was {ally_dist}m away, preventing any trade on your death.",
        "Challenging without ally crossfire leaves {location} open upon elimination.",
        "The {ally_dist}m separation from your team eliminates immediate refrag capability.",
        "Challenging alone in {location} offers no possibility of a trade kill.",
        "Isolated by {ally_dist}m, any elimination suffered here cannot be converted by allies.",
        "Taking this duel in {location} without a second contact point grants opponents an untraded frag."
    ],
    "economy_mismatch": [
        "Spending {credits} credits leaves the team staggered on subsequent rounds.",
        "Forcing with limited reserves risks consecutive eco rounds if unsuccessful.",
        "Purchasing here breaks economy sync with team funds.",
        "Unbudgeted spending compromises full-buy consistency on upcoming rounds.",
        "Diverting {credits} credits delays your team's access to rifles.",
        "Forced investment with thin bank reserves puts next round's buy in jeopardy."
    ],
    "unfavorable_numbers": [
        "Facing {enemies} opponents with {allies} allies alive requires tactical patience.",
        "Challenging into a numerical disadvantage of {allies}v{enemies} reduces win probability.",
        "In a {allies}v{enemies} situation, unforced duels surrender round control.",
        "Down {allies} against {enemies}, isolating engagements is necessary before committing.",
        "Numerical deficit ({allies} vs {enemies}) requires drawing opponents into individual mistakes.",
        "When down {allies} to {enemies}, gambling on open duels reduces round steal odds."
    ],
    "dry_peek_available_util": [
        "Peeking dry while holding {util} utility charges concedes tactical advantage.",
        "Having {util} abilities unused leaves you vulnerable to established angles.",
        "Dry-peeking into {location} ignores available tools to compromise enemy crosshairs.",
        "Unused utility ({util} charges) could have cleared {location} safely.",
        "Retaining {util} abilities while taking a raw duel exposes you to prepared crosshairs.",
        "Contesting {location} without expending your {util} abilities surrenders utility utility."
    ]
}

EFFECT_VARIATIONS = {
    "preserves_life": [
        "Preserves player life and retains crossfire pressure.",
        "Keeps you alive to contest subsequent site hits.",
        "Maintains defensive numbers for late-round retakes.",
        "Ensures round survivability and retains purchased equipment."
    ],
    "enables_trade": [
        "Guarantees a refrag opportunity if contact occurs.",
        "Enables synchronous fire and increases duel success.",
        "Ensures an ally can immediately trade your elimination.",
        "Creates a 2-on-1 contact point against isolated defenders."
    ],
    "stabilizes_economy": [
        "Secures full loadouts for the squad next round.",
        "Stabilizes team finances for high-impact rounds.",
        "Protects economy momentum into decisive rounds.",
        "Aligns buy cycles with team strategies."
    ],
    "regains_control": [
        "Restores spatial control and forces enemy hesitation.",
        "Slows enemy site execution and buys time for rotates.",
        "Controls site tempo and demands enemy utility expenditure.",
        "Forces opponents to clear difficult angles with reduced clock."
    ]
}

def pick_text(pool: list, seed: int) -> str:
    rng = random.Random(seed)
    return rng.choice(pool)

def format_recommendation(action_key: str, why_key: str, effect_key: str, ctx: dict, seed: int) -> dict:
    act_pool = ACTION_VARIATIONS.get(action_key, ["Fall back to a safer position."])
    why_pool = WHY_VARIATIONS.get(why_key, ["The position offered low trade potential."])
    eff_pool = EFFECT_VARIATIONS.get(effect_key, ["Improves round survival."])

    # Template replacements
    anchor = "Spawn Lane" if ctx.get("side") == "defense" else "Rotate Lane"
    rep = {
        "anchor_point": anchor,
        "location": ctx.get("location", "the angle"),
        "hp": str(ctx.get("hp", 100)),
        "ally_dist": str(ctx.get("nearest_ally_m", 15.0)),
        "round_no": str(ctx.get("round_no", 1)),
        "credits": str(ctx.get("credits_spent", 0)),
        "next_round": str(ctx.get("round_no", 1) + 1),
        "allies": str(ctx.get("allies_alive", 1)),
        "enemies": str(ctx.get("enemies_alive", 2)),
        "util": str(ctx.get("utility_available", 1))
    }

    act_seed = int(hashlib.md5(f"{action_key}_{seed}_{ctx.get('round_no', 0)}".encode()).hexdigest(), 16) % 100000
    why_seed = int(hashlib.md5(f"{why_key}_{seed}_{ctx.get('location', '')}_{ctx.get('round_no', 0)}".encode()).hexdigest(), 16) % 100000
    eff_seed = int(hashlib.md5(f"{effect_key}_{seed}_{ctx.get('side', '')}".encode()).hexdigest(), 16) % 100000

    action_tmpl = pick_text(act_pool, act_seed)
    why_tmpl = pick_text(why_pool, why_seed)
    eff_tmpl = pick_text(eff_pool, eff_seed)

    for k, v in rep.items():
        action_tmpl = action_tmpl.replace(f"{{{k}}}", v)
        why_tmpl = why_tmpl.replace(f"{{{k}}}", v)
        eff_tmpl = eff_tmpl.replace(f"{{{k}}}", v)

    return {
        "action": action_tmpl,
        "why": why_tmpl,
        "expected_effect": eff_tmpl,
        "basis": "heuristic"
    }

def format_counterfactual(what_happened: str, factors: list, alt_steps: list, likely_effect: str, pattern_info: dict, confidence: float) -> dict:
    return {
        "what_happened": what_happened,
        "why_suboptimal": factors,
        "alternative": {
            "steps": alt_steps
        },
        "likely_effect": likely_effect,
        "cognitive_pattern": pattern_info,
        "confidence": round(confidence, 2),
        "label": "Ryokai estimate"
    }
