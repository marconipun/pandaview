import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Role(str, enum.Enum):
    manager = "manager"
    landlord = "landlord"
    trade = "trade"
    cto = "cto"  # company admin: sees everything read-only, insights, accounts (D-025)


DEMO_DOMAIN = "@pandaview.demo"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(120))
    role: Mapped[Role] = mapped_column(Enum(Role, name="user_role"))
    phone: Mapped[str | None] = mapped_column(String(40), default=None)
    trade_type: Mapped[str | None] = mapped_column(String(60), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # The manager who created this account on the People page (None for demo and seeded accounts).
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    # When the person set their own password; None = invited, can't sign in yet.
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Set by a CTO: the account can't sign in until reactivated (D-025).
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    @property
    def is_demo(self) -> bool:
        """The public demo accounts (one-tap logins on the live site)."""
        return self.email.endswith(DEMO_DOMAIN)
