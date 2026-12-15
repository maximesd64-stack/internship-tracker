"""API schemas. Pydantic validates every request before it reaches the database."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

Status = Literal["wishlist", "applied", "interview", "offer", "rejected"]
STATUSES: tuple[str, ...] = ("wishlist", "applied", "interview", "offer", "rejected")


class ApplicationIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    position: str = Field(min_length=1, max_length=160)
    url: HttpUrl | None = None
    status: Status = "wishlist"
    location: str | None = Field(default=None, max_length=120)
    applied_on: date | None = None
    offer_text: str = Field(default="", max_length=20_000)
    notes: str = Field(default="", max_length=5_000)


class ApplicationUpdate(BaseModel):
    """Partial update: only the fields sent are changed."""

    company: str | None = Field(default=None, min_length=1, max_length=120)
    position: str | None = Field(default=None, min_length=1, max_length=160)
    url: HttpUrl | None = None
    status: Status | None = None
    location: str | None = Field(default=None, max_length=120)
    applied_on: date | None = None
    offer_text: str | None = Field(default=None, max_length=20_000)
    notes: str | None = Field(default=None, max_length=5_000)


class Application(BaseModel):
    id: int
    company: str
    position: str
    url: str | None
    status: Status
    location: str | None
    applied_on: date | None
    offer_text: str
    notes: str
    created_at: datetime
    updated_at: datetime


class StatusEvent(BaseModel):
    id: int
    application_id: int
    from_status: Status | None
    to_status: Status
    at: datetime


class Stats(BaseModel):
    total: int
    by_status: dict[str, int]
    applied: int = Field(description="Applications actually sent (not on the wishlist)")
    response_rate: float = Field(description="Share of sent applications that got an answer")
    interview_rate: float = Field(
        description="Share of sent applications that reached an interview"
    )
    offers: int


class MatchRequest(BaseModel):
    cv_text: str = Field(min_length=1, max_length=20_000)
    offer_text: str = Field(min_length=1, max_length=20_000)


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    matched: list[str]
    missing: list[str]
    extra: list[str]
    text_similarity: float
    suggestions: list[str]


class AdviceResponse(BaseModel):
    advice: str
    match: MatchResult
