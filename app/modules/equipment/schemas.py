from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.modules.equipment.models import EquipmentCategory


class EquipmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(
        min_length=2, max_length=160, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    category: EquipmentCategory
    daily_rate_bdt: int = Field(gt=0)
    monthly_rate_bdt: int = Field(gt=0)
    deposit_bdt: int = Field(ge=0)
    delivery_fee_bdt: int = Field(default=500, ge=0)
    stock: int = Field(default=0, ge=0)
    requires_refill: bool = False
    requires_prescription: bool = False
    specs: dict[str, Any] = Field(default_factory=dict)
    description: str = Field(min_length=5)


class EquipmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    category: EquipmentCategory | None = None
    daily_rate_bdt: int | None = Field(default=None, gt=0)
    monthly_rate_bdt: int | None = Field(default=None, gt=0)
    deposit_bdt: int | None = Field(default=None, ge=0)
    delivery_fee_bdt: int | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    requires_refill: bool | None = None
    requires_prescription: bool | None = None
    specs: dict[str, Any] | None = None
    description: str | None = Field(default=None, min_length=5)
    is_active: bool | None = None


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    category: EquipmentCategory
    daily_rate_bdt: int
    monthly_rate_bdt: int
    deposit_bdt: int
    delivery_fee_bdt: int
    stock: int
    requires_refill: bool
    requires_prescription: bool
    specs: dict[str, Any]
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
