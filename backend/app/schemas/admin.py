"""CTO: company insights and accounts (D-025)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.models import Role


class Count(BaseModel):
    label: str
    count: int


class MonthCount(BaseModel):
    month: str  # "2026-12"
    inspections: int
    findings: int


class ManagerRow(BaseModel):
    id: int
    name: str
    properties: int
    inspections_this_month: int
    findings_to_review: int
    quotes_waiting: int


class PeopleCounts(BaseModel):
    role: Literal["manager", "landlord", "trade"]
    active: int
    invited: int
    suspended: int


class CompanyInsights(BaseModel):
    demo: bool  # the public demo CTO: demo company only
    properties: int
    inspections_by_status: list[Count]
    reports: int
    reports_signed: int
    findings_by_severity: list[Count]
    findings_by_status: list[Count]
    top_issues: list[Count]
    quote_requests_open: int
    quote_requests_accepted: int
    average_quote_pence: int | None
    accepted_value_pence: int
    average_days_to_accept: float | None
    people: list[PeopleCounts]
    ai_jobs: list[Count]  # by provider: gemini, gemini+mock, mock
    pictures_analysed: int
    ai_jobs_failed: int
    months: list[MonthCount]
    managers: list[ManagerRow]


class AccountRow(BaseModel):
    id: int
    name: str
    email: str
    role: Role
    status: Literal["active", "invited", "suspended"]
    works_with: list[str]  # managers, for landlords and tradespeople
    created_at: datetime
    is_demo: bool
    can_suspend: bool


class Accounts(BaseModel):
    can_manage: bool  # false for the public demo CTO
    accounts: list[AccountRow]


class ManagerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)


class ManagerCreated(BaseModel):
    account: AccountRow
    invite_token: str
    invite_expires_at: datetime
