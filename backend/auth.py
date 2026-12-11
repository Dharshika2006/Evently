import os
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["authentication"])
password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash("unused-password-for-timing")
bearer = HTTPBearer(auto_error=False)
Database = Annotated[Session, Depends(get_db)]


def jwt_secret():
    secret = os.getenv("EVENTLY_JWT_SECRET", "")
    if len(secret.encode()) < 32:
        raise HTTPException(503, "Authentication is not configured")
    return secret


def invalid_credentials():
    return HTTPException(401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Database,
):
    if credentials is None:
        raise invalid_credentials()
    try:
        claims = jwt.decode(
            credentials.credentials, jwt_secret(), algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise invalid_credentials() from None

    user = db.get(User, user_id)
    if user is None:
        raise invalid_credentials()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: RegisterRequest, db: Database):
    user = User(
        name=data.name, email=data.email.lower(),
        password_hash=password_hasher.hash(data.password), role="user",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email address already registered") from None
    db.refresh(user)
    return user


@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, db: Database):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    stored_hash = user.password_hash if user else dummy_hash
    if not password_hasher.verify(data.password, stored_hash) or user is None:
        raise invalid_credentials()

    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=1)},
        jwt_secret(),
        algorithm="HS256",
    )
    return {"access_token": token, "user": user}
