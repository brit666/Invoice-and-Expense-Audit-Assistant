from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import make_token, verify_password
from ..db import get_db
from ..deps import current_user
from ..models import User
from ..schemas import LoginIn, UserOut

router = APIRouter()


def user_out(u: User) -> UserOut:
    return UserOut(id=str(u.id), email=u.email, name=u.name, role=u.role)


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"token": make_token(user.id), "user": user_out(user)}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.get("/health")
def health():
    return {"status": "ok"}
