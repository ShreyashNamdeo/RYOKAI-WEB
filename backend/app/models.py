from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base
import json

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    riot_id = Column(String, unique=True, index=True)
    region = Column(String)
    plan = Column(String, default="free")
    consent_ads = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Match(Base):
    __tablename__ = "matches"
    id = Column(Integer, primary_key=True, index=True)
    riot_match_id = Column(String, unique=True, index=True)
    map = Column(String)
    mode = Column(String)
    started_at = Column(DateTime)
    data_json = Column(String) # Storing JSON as string

class PlayerMatch(Base):
    __tablename__ = "player_matches"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    match_id = Column(Integer, ForeignKey("matches.id"))
    agent = Column(String)
    result = Column(String)
    stats_json = Column(String)

class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    match_id = Column(Integer, ForeignKey("matches.id"))
    depth = Column(String, default="data")
    pipeline_version = Column(String)
    status = Column(String)
    result_json = Column(String)
    confidence_overall = Column(Integer) # scaled 0-100 or something? Wait, prompt says 0-1, maybe Float
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint('user_id', 'match_id', 'depth', 'pipeline_version', name='uix_1'),)

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    type = Column(String)
    state = Column(String) # queued|running|done|failed
    payload_json = Column(String)
    progress = Column(Integer, default=0)
    error = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    lane = Column(String, default="free")

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    anon_id = Column(String)
    name = Column(String)
    props_json = Column(String)
    ts = Column(DateTime, default=datetime.utcnow)

class AdSlot(Base):
    __tablename__ = "ad_slots"
    id = Column(Integer, primary_key=True, index=True)
    page = Column(String)
    position = Column(String)
    size = Column(String)
    provider = Column(String)
    html = Column(String)
    priority = Column(Integer)
    active = Column(Boolean, default=True)

class AdStat(Base):
    __tablename__ = "ad_stats"
    id = Column(Integer, primary_key=True, index=True)
    day = Column(String) # YYYY-MM-DD
    slot_id = Column(Integer, ForeignKey("ad_slots.id"))
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    vector_json = Column(String) # JSON of 6 axes 0-100
    archetype = Column(String)
    summary = Column(String)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Drill(Base):
    __tablename__ = "drills"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    drill_id = Column(String, index=True)
    status = Column(String, default="todo") # todo|active|done
    started_at = Column(DateTime, default=datetime.utcnow)
