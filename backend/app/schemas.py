from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class LoginRequest(BaseModel):
    riot_id: str
    region: str

class UserResponse(BaseModel):
    id: int
    riot_id: str
    region: str
    plan: str
    consent_ads: bool

class EventRequest(BaseModel):
    name: str
    props: Dict[str, Any]
    anon_id: str
