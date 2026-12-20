"""Import every model here so Alembic and tests see the full schema."""

from app.models.user import Role, User

__all__ = ["Role", "User"]
