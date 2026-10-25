import threading
import time
import json
import traceback
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import Job

def create_job(db: Session, job_type: str, payload: dict, lane: str = "free") -> int:
    job = Job(type=job_type, state="queued", payload_json=json.dumps(payload), lane=lane)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job.id

def _worker_loop():
    while True:
        try:
            db = SessionLocal()
            # Pick pro lane first, then free
            job = db.query(Job).filter(Job.state == "queued").order_by(Job.lane.desc(), Job.created_at.asc()).first()
            if not job:
                db.close()
                time.sleep(2)
                continue
            
            job.state = "running"
            db.commit()

            try:
                # Process based on type
                if job.type == "ingest_sync":
                    from app.services.ingest import sync_user
                    payload = json.loads(job.payload_json)
                    user_id = payload.get("user_id")
                    if user_id:
                        sync_user(user_id, db)
                    job.progress = 100
                elif job.type == "analysis":
                    from app.services.analysis_tier1 import run_analysis
                    payload = json.loads(job.payload_json)
                    match_id = payload.get("match_id")
                    user_id = payload.get("user_id")
                    run_analysis(db, job.id, user_id, match_id)
                else:
                    raise Exception(f"Unknown job type {job.type}")
                
                job.state = "done"
                db.commit()
            except Exception as e:
                db.rollback() # rollback if any uncommitted
                import logging
                logging.error(f"Job {job.id} failed with error: {e}", exc_info=True)
                job.state = "failed"
                # Store plain error message without raw traceback
                job.error = str(e).split("\n")[0] if str(e) else "Job execution failed"
                db.commit()
            finally:
                db.close()

        except Exception as e:
            # Prevent worker crash
            print("Worker loop error:", e)
            time.sleep(5)

def start_worker():
    t = threading.Thread(target=_worker_loop, daemon=True)
    t.start()
