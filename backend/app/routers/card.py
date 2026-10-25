from fastapi import APIRouter, Response
from sqlalchemy.orm import Session
from fastapi import Depends
from app.db import get_db
from app.models import User, Report

router = APIRouter()

@router.get("/{riot_id}.svg")
def get_mind_card(riot_id: str, db: Session = Depends(get_db)):
    # Very simple mock SVG
    svg = f"""<svg width="1200" height="630" xmlns="http://www.w3.org/2000/svg">
        <rect width="1200" height="630" fill="#1a1a2e"/>
        <text x="600" y="315" font-family="Inter, sans-serif" font-size="48" fill="#6d3fd6" text-anchor="middle">Ryokai: {riot_id}</text>
        <text x="600" y="400" font-family="Inter, sans-serif" font-size="24" fill="#ffffff" text-anchor="middle">Top Strengths: Disciplined post-kill positioning</text>
        <text x="600" y="600" font-family="Inter, sans-serif" font-size="16" fill="#888" text-anchor="middle">Not endorsed by Riot Games</text>
    </svg>"""
    return Response(content=svg, media_type="image/svg+xml")
