from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.modules.requests.models import RequestStatus, RequestType


class RentalPlan(StrEnum):
    DAILY = "daily"
    MONTHLY = "monthly"


class RentalItemInput(BaseModel):
    slug: str = Field(min_length=2, max_length=160)
    plan: RentalPlan = RentalPlan.MONTHLY
    quantity: int = Field(default=1, ge=1, le=5)
    duration: int = Field(default=1, ge=1, le=90)


class RentalRequestCreate(BaseModel):
    patient_name: str = Field(min_length=2, max_length=120)
    contact_phone: str = Field(min_length=10, max_length=20)
    dhaka_zone: str = Field(min_length=2, max_length=80)
    address: str = Field(min_length=5, max_length=500)
    preferred_date: date
    items: list[RentalItemInput] = Field(min_length=1, max_length=10)
    notes: str | None = Field(default=None, max_length=1000)


class DiagnosticRequestCreate(BaseModel):
    patient_name: str = Field(min_length=2, max_length=120)
    contact_phone: str = Field(min_length=10, max_length=20)
    dhaka_zone: str = Field(min_length=2, max_length=80)
    address: str = Field(min_length=5, max_length=500)
    preferred_date: date
    test_slugs: list[str] = Field(min_length=1, max_length=15)
    notes: str | None = Field(default=None, max_length=1000)


class RequestStatusUpdate(BaseModel):
    status: RequestStatus
    notes: str | None = Field(default=None, max_length=1000)


class ServiceRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    request_type: RequestType
    status: RequestStatus
    patient_name: str
    contact_phone: str
    dhaka_zone: str
    address: str
    preferred_date: date
    estimated_total_bdt: int
    items_snapshot: list[dict[str, Any]]
    notes: str | None
    created_at: datetime
    updated_at: datetime
