from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.modules.diagnostics.models import TestCategory


class DiagnosticCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(
        min_length=2, max_length=160, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    code: str = Field(min_length=2, max_length=32)
    category: TestCategory
    price_bdt: int = Field(gt=0)
    fasting_hours: int = Field(default=0, ge=0, le=24)
    sample_type: str = Field(min_length=2, max_length=80)
    report_hours: int = Field(default=24, ge=1, le=168)
    home_collection: bool = True
    details: dict[str, Any] = Field(default_factory=dict)
    description: str = Field(min_length=5)


class DiagnosticUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    code: str | None = Field(default=None, min_length=2, max_length=32)
    category: TestCategory | None = None
    price_bdt: int | None = Field(default=None, gt=0)
    fasting_hours: int | None = Field(default=None, ge=0, le=24)
    sample_type: str | None = Field(default=None, min_length=2, max_length=80)
    report_hours: int | None = Field(default=None, ge=1, le=168)
    home_collection: bool | None = None
    details: dict[str, Any] | None = None
    description: str | None = Field(default=None, min_length=5)
    is_active: bool | None = None


class DiagnosticResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    code: str
    category: TestCategory
    price_bdt: int
    fasting_hours: int
    sample_type: str
    report_hours: int
    home_collection: bool
    details: dict[str, Any]
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
