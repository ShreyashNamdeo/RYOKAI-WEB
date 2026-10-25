import json
import time
from sqlalchemy.orm import Session
from app.models import Report, Match, Job
from app.config import settings

def run_analysis(db: Session, job_id: int, user_id: int, match_id: int):
    # Fetch job to update progress
    job = db.query(Job).filter(Job.id == job_id).first()
    
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise ValueError("Match not found")
        
    data = json.loads(match.data_json)
    rounds_data = data.get("rounds", [])
    
    report_rounds = []
    
    habits_tracker = {"over_peek": 0, "bad_buy": 0}
    
    total_rounds = len(rounds_data)
    for i, r in enumerate(rounds_data):
        if settings.RIOT_MODE == "mock":
            time.sleep(0.15) # 150ms artificial delay
            
        round_no = r.get("round_no")
        decisions = []
        
        eco = r.get("economy", {}).get("player", {})
        buy_type = eco.get("buy_type")
        credits_spent = eco.get("credits_spent", 0)
        
        # bad buy logic: force when broke, save when full
        if buy_type == "force" and credits_spent < 2500:
            decisions.append({
                "t_ms": 0, "type": "buy", "verdict": "costly",
                "reason": "Forced a buy when the team economy couldn't support it.",
                "confidence": 0.8
            })
            habits_tracker["bad_buy"] += 1
        elif buy_type == "eco" and credits_spent > 3000:
            decisions.append({
                "t_ms": 0, "type": "buy", "verdict": "costly",
                "reason": "Saved credits when a full buy was affordable.",
                "confidence": 0.8
            })
            habits_tracker["bad_buy"] += 1

        events = r.get("events", {})
        kills = events.get("kills", [])
        
        got_kill = False
        kill_time = 0
        for k in kills:
            if k["killer"] == "player":
                got_kill = True
                kill_time = k["time_ms"]
                decisions.append({
                    "t_ms": kill_time, "type": "push", "verdict": "good",
                    "reason": "Secured an important frag.",
                    "confidence": 0.9
                })
            elif k["victim"] == "player":
                if got_kill and k["time_ms"] - kill_time < 5000:
                    decisions.append({
                        "t_ms": k["time_ms"], "type": "hold", "verdict": "risky",
                        "reason": "Over-peeked shortly after getting a kill instead of falling back.",
                        "confidence": 0.7
                    })
                    habits_tracker["over_peek"] += 1
                elif not got_kill and k["time_ms"] < 15000:
                    decisions.append({
                        "t_ms": k["time_ms"], "type": "push", "verdict": "costly",
                        "reason": "Died early without support.",
                        "confidence": 0.85
                    })

        report_rounds.append({
            "round_no": round_no,
            "decisions": decisions
        })
        
        if job:
            job.progress = int(((i + 1) / total_rounds) * 100)
            db.commit()

    habits = []
    if habits_tracker["over_peek"] >= 2:
        habits.append({
            "name": "Over-peeking", "evidence": f"Found {habits_tracker['over_peek']} rounds with rapid deaths after a kill.", "confidence": 0.8
        })
    if habits_tracker["bad_buy"] >= 2:
        habits.append({
            "name": "Poor Economy Management", "evidence": f"Found {habits_tracker['bad_buy']} rounds with questionable buys.", "confidence": 0.85
        })

    strengths = []
    if habits_tracker["over_peek"] == 0:
        strengths.append("Disciplined post-kill positioning")

    report_data = {
        "match_id": match_id,
        "pipeline_version": "t1-0.1",
        "summary": "Analysis complete.",
        "rounds": report_rounds,
        "habits": habits,
        "strengths": strengths,
        "drill": "Focus on falling back after initial contact.",
        "confidence_overall": 0.85
    }

    report = db.query(Report).filter(
        Report.user_id == user_id,
        Report.match_id == match_id,
        Report.depth == "data",
        Report.pipeline_version == "t1-0.1"
    ).first()
    if not report:
        report = Report(
            user_id=user_id,
            match_id=match_id,
            depth="data",
            pipeline_version="t1-0.1",
            status="done",
            result_json=json.dumps(report_data),
            confidence_overall=int(0.85 * 100)
        )
        db.add(report)
    else:
        report.status = "done"
        report.result_json = json.dumps(report_data)
        report.confidence_overall = int(0.85 * 100)
    db.commit()
    db.refresh(report)

    if job:
        job.progress = 100
        job.payload_json = json.dumps({"report_id": report.id})
        db.commit()
