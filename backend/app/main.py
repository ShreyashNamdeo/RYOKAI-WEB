import os
import asyncio
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

from app.db import engine, Base, SessionLocal
from app.models import AdSlot
from app.config import settings

from app.routers import auth, stats, matches, analysis, events, ads, admin, foundations, card, intel, coach, training

def seed_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(AdSlot).count() == 0:
        slots = [
            AdSlot(page="home", position="top", size="728x90", provider="mock", html="<div class='ad-placeholder'>Mock Ad Home</div>", priority=1),
            AdSlot(page="dashboard", position="top", size="728x90", provider="mock", html="<div class='ad-placeholder'>Mock Ad Dashboard</div>", priority=1),
            AdSlot(page="foundations", position="sidebar", size="300x250", provider="mock", html="<div class='ad-placeholder'>Mock Ad Foundations</div>", priority=1),
            AdSlot(page="stats-sidebar", position="sidebar", size="300x250", provider="mock", html="<div class='ad-placeholder'>Mock Ad Stats</div>", priority=1),
        ]
        db.add_all(slots)
        db.commit()
    db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_db()
    # start jobs worker
    import app.services.jobs as jobs
    jobs.start_worker()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(stats.router, prefix="/api/stats", tags=["stats"])
app.include_router(matches.router, prefix="/api/matches", tags=["matches"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(ads.router, prefix="/api/ads", tags=["ads"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(foundations.router, prefix="/api/foundations", tags=["foundations"])
app.include_router(card.router, prefix="/api/card", tags=["card"])
app.include_router(intel.router, prefix="/api/intel", tags=["intel"])
app.include_router(coach.router, prefix="/api/coach", tags=["coach"])
app.include_router(training.router, prefix="/api/training", tags=["training"])

# Mount static files
frontend_dir = os.path.join(os.path.dirname(__file__), "../../frontend")
app.mount("/css", StaticFiles(directory=os.path.join(frontend_dir, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(frontend_dir, "js")), name="js")

@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(frontend_dir, "index.html"))

@app.get("/{page}.html")
async def serve_pages(page: str):
    file_path = os.path.join(frontend_dir, f"{page}.html")
    if os.path.exists(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(frontend_dir, "index.html"))
