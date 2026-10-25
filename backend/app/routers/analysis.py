import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db import get_db
from app.routers.auth import get_current_user
from app.models import User, Report, Job, Match
from app.services.jobs import create_job

router = APIRouter()

@router.post("/{match_id}")
def trigger_analysis(match_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Check cache
    report = db.query(Report).filter(Report.match_id == match_id, Report.user_id == user.id, Report.pipeline_version == "t1-0.1").first()
    if report and report.status == "done":
        return {"cached": True, "report": json.loads(report.result_json)}
    
    # Create job
    job_id = create_job(db, "analysis", {"match_id": match_id, "user_id": user.id}, lane=user.plan)
    return {"cached": False, "job_id": job_id}

@router.get("/job/{job_id}/stream")
async def stream_analysis(job_id: int, request: Request, db: Session = Depends(get_db)):
    async def event_generator():
        last_progress = -1
        while True:
            if await request.is_disconnected():
                break
                
            db.expire_all() # ensure fresh read
            job = db.query(Job).filter(Job.id == job_id).first()
            if not job:
                yield f"data: {json.dumps({'error': 'Job not found'})}\n\n"
                break
                
            if job.state == "failed":
                yield f"data: {json.dumps({'error': job.error})}\n\n"
                break
                
            if job.progress != last_progress:
                yield f"data: {json.dumps({'progress': job.progress})}\n\n"
                if job.progress >= 50 and last_progress < 50:
                    yield f"data: {json.dumps({'insight': 'Analyzing player decisions...'})}\n\n"
                last_progress = job.progress
                
            if job.state == "done":
                payload = json.loads(job.payload_json)
                report_id = payload.get("report_id")
                report = db.query(Report).filter(Report.id == report_id).first()
                if report:
                    yield f"data: {json.dumps({'done': True, 'report': json.loads(report.result_json)})}\n\n"
                else:
                    yield f"data: {json.dumps({'done': True, 'report': None})}\n\n"
                break
                
            await asyncio.sleep(0.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
