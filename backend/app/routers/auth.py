from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.demo import DEMO_USERS
from app.deps import get_current_user
from app.models import User
from app.schemas.auth import DemoAccount, LoginRequest, TokenResponse, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    # An invited person has no password until they open their link (activated_at is None).
    if user is None or user.activated_at is None or not verify_password(body.password, user.password_hash):
        # Same message for unknown email and wrong password: don't reveal which.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    if user.suspended_at is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is suspended. Contact your company.")
    token = create_access_token(user.id, user.role.value)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/demo-accounts", response_model=list[DemoAccount])
def demo_accounts() -> list[DemoAccount]:
    """Lists demo logins for the login page. Hidden in production unless SHOW_DEMO_ACCOUNTS is on."""
    if not get_settings().demo_accounts_visible:
        return []
    return [DemoAccount(role=u["role"], email=u["email"], name=u["name"]) for u in DEMO_USERS]
