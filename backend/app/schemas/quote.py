"""Trade quotes (M8)."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.models import Severity
from app.schemas.report import ReportEvidence

Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]

RequestStatus = Literal["open", "accepted"]
QuoteStatus = Literal["submitted", "withdrawn", "accepted", "declined"]


class TradeOut(BaseModel):
    id: int
    name: str
    trade_type: str | None
    phone: str | None = None
    email: str | None = None


class QuoteOut(BaseModel):
    id: int
    trade_id: int
    amount_pence: int
    days: int
    earliest_start: date | None
    message: str | None
    status: QuoteStatus
    recommended: bool
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    id: int
    sender_name: str
    from_trade: bool
    body: str
    created_at: datetime


class JobFinding(BaseModel):
    id: int
    item: str
    condition: str
    severity: Severity
    recommended_action: str
    room_name: str
    evidence: ReportEvidence | None


class InviteOut(BaseModel):
    """One invited tradesperson, their quote and the messages with them."""

    trade: TradeOut
    quote: QuoteOut | None
    messages: list[MessageOut]


class QuoteRequestOut(BaseModel):
    """The request as the manager or landlord sees it: every invited tradesperson and quote."""

    id: int
    status: RequestStatus
    property_id: int
    property_name: str
    inspection_id: int
    finding: JobFinding
    note: str | None
    needed_by: date | None
    created_at: datetime
    accepted_by_name: str | None
    accepted_at: datetime | None
    invites: list[InviteOut]
    can_manage: bool  # the property's manager: invite, recommend, message, resolve
    can_accept: bool
    finding_status: str


class TradeJobOut(BaseModel):
    """The request as an invited tradesperson sees it: only their own quote and messages. The full address
    and the landlord's name are shown once their quote is accepted."""

    id: int
    status: RequestStatus
    property_name: str
    address: str | None
    finding: JobFinding
    note: str | None
    needed_by: date | None
    created_at: datetime
    manager: TradeOut  # who to contact
    quote: QuoteOut | None
    messages: list[MessageOut]
    outcome: Literal["waiting", "accepted", "declined"]


class QuoteRequestListItem(BaseModel):
    id: int
    status: RequestStatus
    property_name: str
    item: str
    severity: Severity
    room_name: str
    created_at: datetime
    quotes: int  # submitted or accepted quotes (for a tradesperson: their own, 0 or 1)
    lowest_pence: int | None
    needs_you: bool
    label: str  # short status for the list, e.g. "2 quotes", "Quote sent", "Accepted"


class QuoteRequestIn(BaseModel):
    trade_ids: list[int] = Field(min_length=1, max_length=10)
    note: Note | None = None
    needed_by: date | None = None


class QuoteIn(BaseModel):
    amount_pence: int = Field(gt=0, le=100_000_000)  # up to £1,000,000
    days: int = Field(ge=1, le=365)
    earliest_start: date | None = None
    message: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class MessageIn(BaseModel):
    body: Body
    trade_id: int | None = None  # the manager says which tradesperson; a tradesperson writes to the manager
