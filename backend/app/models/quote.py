"""Trade quotes (M8): a finding becomes a quote request, invited tradespeople quote, one quote is accepted (D-013, D-022).

Statuses are plain strings, not database enums, so migrations stay the same on SQLite and Postgres.
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# QuoteRequest.status
REQUEST_OPEN = "open"
REQUEST_ACCEPTED = "accepted"

# Quote.status
QUOTE_SUBMITTED = "submitted"
QUOTE_WITHDRAWN = "withdrawn"
QUOTE_ACCEPTED = "accepted"
QUOTE_DECLINED = "declined"


class QuoteRequest(Base):
    """One request per finding. The manager invites tradespeople to it, and can invite more later."""

    __tablename__ = "quote_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), unique=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    needed_by: Mapped[date | None] = mapped_column(Date, default=None)
    status: Mapped[str] = mapped_column(String(20), default=REQUEST_OPEN)
    accepted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    invites: Mapped[list["QuoteInvite"]] = relationship(
        back_populates="request", cascade="all, delete-orphan", order_by="QuoteInvite.id"
    )
    quotes: Mapped[list["Quote"]] = relationship(
        back_populates="request", cascade="all, delete-orphan", order_by="Quote.id"
    )
    messages: Mapped[list["QuoteMessage"]] = relationship(
        back_populates="request", cascade="all, delete-orphan", order_by="QuoteMessage.id"
    )


class QuoteInvite(Base):
    """A tradesperson asked to quote. Only invited tradespeople can see the request."""

    __tablename__ = "quote_invites"
    __table_args__ = (UniqueConstraint("request_id", "trade_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("quote_requests.id", ondelete="CASCADE"), index=True)
    trade_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    request: Mapped[QuoteRequest] = relationship(back_populates="invites")


class Quote(Base):
    """A tradesperson's price for the job. One per tradesperson per request; they can change it until one is accepted."""

    __tablename__ = "quotes"
    __table_args__ = (UniqueConstraint("request_id", "trade_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("quote_requests.id", ondelete="CASCADE"), index=True)
    trade_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount_pence: Mapped[int] = mapped_column(Integer)
    days: Mapped[int] = mapped_column(Integer)
    earliest_start: Mapped[date | None] = mapped_column(Date, default=None)
    message: Mapped[str | None] = mapped_column(String(1000), default=None)
    status: Mapped[str] = mapped_column(String(20), default=QUOTE_SUBMITTED)
    recommended: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Set when the tradesperson changes their quote (not when it is recommended, accepted or declined).
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    request: Mapped[QuoteRequest] = relationship(back_populates="quotes")


class QuoteMessage(Base):
    """A message between the manager and one tradesperson about a request. Each thread is private to that pair
    (the landlord can read it)."""

    __tablename__ = "quote_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("quote_requests.id", ondelete="CASCADE"), index=True)
    trade_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    sender_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    body: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    request: Mapped[QuoteRequest] = relationship(back_populates="messages")
