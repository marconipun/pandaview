from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.models import Role

PersonStatus = Literal["invited", "active", "paused"]


class PersonRow(BaseModel):
    id: int
    name: str
    email: str
    role: Role
    phone: str | None = None
    trade_type: str | None = None
    note: str | None = None
    status: PersonStatus
    added_by_me: bool
    can_edit: bool  # name, email, phone, trade: only people I added who haven't set a password yet
    properties: list[str] = []  # my properties this landlord is linked to
    added_at: datetime


class PersonIn(BaseModel):
    role: Literal["landlord", "trade"]
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    trade_type: str | None = Field(default=None, max_length=60)
    note: str | None = Field(default=None, max_length=300)


class PersonUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    trade_type: str | None = Field(default=None, max_length=60)
    note: str | None = Field(default=None, max_length=300)


class PersonCreated(BaseModel):
    person: PersonRow
    # Shown once: the one-time link's token. None when the email already had a PandaView account.
    invite_token: str | None = None
    invite_expires_at: datetime | None = None
    existing_account: bool = False


class InviteLink(BaseModel):
    invite_token: str
    invite_expires_at: datetime


class InviteInfo(BaseModel):
    name: str
    email: str
    role: Role
    invited_by: str | None = None


class InviteAccept(BaseModel):
    password: str = Field(min_length=8, max_length=128)
