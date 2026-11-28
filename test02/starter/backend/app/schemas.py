from __future__ import annotations

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str
    password: str


class HoldIn(BaseModel):
    pad_id: int
    quantity: int = Field(default=1, ge=1)


class StayIn(BaseModel):
    pad_id: int
    hold_id: int | None = None
    quantity: int = Field(default=1, ge=1)
