from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlalchemy.orm import Session
from itsdangerous import URLSafeSerializer
from app.db import get_db
from app.models import User
from app.schemas import LoginRequest, UserResponse
from app.config import settings

router = APIRouter()

def get_serializer():
    return URLSafeSerializer(settings.SESSION_SECRET, salt="cookie-session")

def get_current_user(request: Request, db: Session = Depends(get_db)):
    cookie = request.cookies.get("session")
    if not cookie:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        serializer = get_serializer()
        user_id = serializer.loads(cookie)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@router.post("/dev-login")
def dev_login(req: LoginRequest, response: Response, db: Session = Depends(get_db)):
    if settings.RIOT_MODE == "live":
        raise HTTPException(status_code=400, detail="dev-login only available in mock mode")
    
    user = db.query(User).filter(User.riot_id == req.riot_id).first()
    if not user:
        user = User(riot_id=req.riot_id, region=req.region)
        db.add(user)
        db.commit()
        db.refresh(user)
    
    from app.services.ingest import trigger_sync
    trigger_sync(user.id, db)
    
    serializer = get_serializer()
    session_data = serializer.dumps(user.id)
    response.set_cookie(key="session", value=session_data, httponly=True)
    return {"message": "Logged in"}

@router.get("/rso/start")
def rso_start():
    raise HTTPException(status_code=501, detail="RSO login not implemented yet. Use dev-login.")

@router.get("/rso/callback")
def rso_callback():
    raise HTTPException(status_code=501, detail="RSO login not implemented yet.")

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session")
    return {"message": "Logged out"}
