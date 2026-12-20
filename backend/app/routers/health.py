from fastapi import APIRouter, Depends

from app.deps import require_roles
from app.models import Role, User
from app.schemas.auth import UserOut

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/manager-only", response_model=UserOut, include_in_schema=False)
def manager_only(user: User = Depends(require_roles(Role.manager))) -> User:
    """Small protected route used by tests to prove role checks work."""
    return user
