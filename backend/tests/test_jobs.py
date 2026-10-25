import time
from app.db import SessionLocal, Base, engine
from app.models import Job
from app.services.jobs import create_job, start_worker

def test_jobs_failure_and_subsequent_completion():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # 1. Job forced to fail
    fail_job_id = create_job(db, "forced_invalid_type", {"test": True})
    
    # 2. Next queued job that should complete
    next_job_id = create_job(db, "ingest_sync", {"user_id": 999999})
    db.close()

    # Start the worker thread
    start_worker()

    # Wait for both jobs to process
    fail_job = None
    next_job = None
    max_wait_seconds = 10
    start_time = time.time()

    while time.time() - start_time < max_wait_seconds:
        poll_db = SessionLocal()
        j1 = poll_db.query(Job).filter(Job.id == fail_job_id).first()
        j2 = poll_db.query(Job).filter(Job.id == next_job_id).first()
        if j1 and j1.state in ("failed", "done") and j2 and j2.state in ("failed", "done"):
            fail_job = j1
            next_job = j2
            poll_db.close()
            break
        poll_db.close()
        time.sleep(0.1)

    assert fail_job is not None, "Forced failure job was not processed in time"
    assert fail_job.state == "failed"
    assert fail_job.error is not None
    assert len(fail_job.error) > 0
    assert "Unknown job type forced_invalid_type" in fail_job.error
    assert "Traceback" not in fail_job.error
    assert "File " not in fail_job.error

    assert next_job is not None, "Next queued job was not processed in time"
    assert next_job.state == "done"
