"""POST /auth/login — issue a token."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.auth import login

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"


@router.post("/login", response_model=TokenOut)
def do_login(payload: LoginIn) -> TokenOut:
    token = login(payload.username, payload.password)
    return TokenOut(token=token)