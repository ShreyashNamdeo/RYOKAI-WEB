from collections import defaultdict

DRILL_CATALOG = [
    {
        "id": "drill_repeek_discipline",
        "pattern_id": "Over-commitment after first contact",
        "title": "Post-Contact Disengagement",
        "why": "Repeated repeeking leaves you exposed to immediate enemy refrags while isolated.",
        "steps": [
            "Take initial shot burst from your chosen angle.",
            "Release sightline immediately regardless of hit confirmation.",
            "Fallback 8-10 meters to an off-angle or regroup with an ally.",
            "Call out enemy position before re-clearing."
        ],
        "target_metric": "Zero unassisted repeeks across 5 consecutive matches",
        "retest_after_matches": 5
    },
    {
        "id": "drill_trade_spacing",
        "pattern_id": "Failed trade support",
        "title": "Trade Spacing Discipline",
        "why": "Engaging while separated by more than 15 meters prevents your team from trading your death.",
        "steps": [
            "Check minimap for ally positioning before initiating contact.",
            "Maintain 6-12 meter separation from entry fragger.",
            "Swing 1.5 seconds after ally makes first contact.",
            "Crossfire the enemy target simultaneously."
        ],
        "target_metric": "Maintain under 15m nearest ally distance on 80% of opening engagements",
        "retest_after_matches": 5
    },
    {
        "id": "drill_economy_hygiene",
        "pattern_id": "Unplanned force buys",
        "title": "Coordinated Economy Sync",
        "why": "Uncoordinated buying breaks team rifle parity across consecutive rounds.",
        "steps": [
            "Check team credit totals at start of buy phase.",
            "Save credits if fewer than 3 teammates can afford full shields and rifle.",
            "Target minimum 3900 credits for upcoming full buy round.",
            "Communicate eco round intent in spawn."
        ],
        "target_metric": "Zero unsynced force buys when team credits average under 3000",
        "retest_after_matches": 4
    },
    {
        "id": "drill_early_exposure",
        "pattern_id": "Early solo exposure",
        "title": "First Contact Patience",
        "why": "Pushing forward without ally support within the first 15 seconds concedes early man advantages.",
        "steps": [
            "Hold passive angle at site entrance for first 15 seconds.",
            "Wait for enemy utility deployment before making initial move.",
            "Sync push timing with team initiator utility.",
            "Fall back to site anchor point if utility is absent."
        ],
        "target_metric": "No solo engagements before 15 seconds on defense",
        "retest_after_matches": 5
    },
    {
        "id": "drill_clutch_pacing",
        "pattern_id": "Late-round rush under pressure",
        "title": "Clutch Clock Management",
        "why": "Rushing forward when numbers are down plays directly into defensive setups.",
        "steps": [
            "Tap objective or fire decoy burst to force opponent rotation.",
            "Reposition silently to create doubt about your location.",
            "Engage only when opponents are forced to commit under time pressure.",
            "Isolate defenders into successive 1v1 duels."
        ],
        "target_metric": "Average clutch engagement delay of at least 8 seconds",
        "retest_after_matches": 5
    },
    {
        "id": "drill_angle_variation",
        "pattern_id": "Repeating a failed angle",
        "title": "Angle Reset After Defeat",
        "why": "Returning to an angle where you were previously eliminated gives opponents pre-aim advantage.",
        "steps": [
            "Note the exact callout where you were eliminated last round.",
            "Choose a different defensive anchor point or hold an off-angle.",
            "Ask a teammate to flash or contest the angle if you must re-clear it.",
            "Never dry-peek the same sightline twice in a row."
        ],
        "target_metric": "Zero consecutive deaths at the same callout location",
        "retest_after_matches": 4
    }
]

def get_drills_for_patterns(patterns: list, user_drills: list = None) -> list:
    """
    Return drills mapped to user patterns, with status (todo|active|done).
    Progress is judged automatically from pattern trend after new matches.
    """
    user_status_map = {d.drill_id: d.status for d in (user_drills or [])}

    res = []
    for d in DRILL_CATALOG:
        # Match pattern
        matched_pat = next((p for p in patterns if p["name"] == d["pattern_id"]), None)
        status = user_status_map.get(d["id"], "todo")

        # Auto-judge progress from pattern trend if active
        if matched_pat and status == "active":
            if matched_pat.get("trend") == "improving":
                status = "done"

        drill_item = dict(d)
        drill_item["status"] = status
        drill_item["pattern_severity"] = matched_pat["severity"] if matched_pat else 0.0
        drill_item["pattern_trend"] = matched_pat["trend"] if matched_pat else "steady"
        res.append(drill_item)

    # Sort drills: active/todo for detected patterns first
    res.sort(key=lambda x: (x["status"] != "active", -x["pattern_severity"]))
    return res
