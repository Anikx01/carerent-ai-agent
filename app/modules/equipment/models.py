from enum import StrEnum
from typing import Any

from sqlalchemy import Boolean, Enum, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class EquipmentCategory(StrEnum):
    OXYGEN = "oxygen"
    MOBILITY = "mobility"
    BED = "bed"
    MONITORING = "monitoring"


class EquipmentItem(Base, TimestampMixin):
    __tablename__ = "equipment_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(160), unique=True, index=True, nullable=False
    )
    category: Mapped[EquipmentCategory] = mapped_column(
        Enum(EquipmentCategory, name="equipment_category", native_enum=False),
        index=True,
        nullable=False,
    )
    daily_rate_bdt: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_rate_bdt: Mapped[int] = mapped_column(Integer, nullable=False)
    deposit_bdt: Mapped[int] = mapped_column(Integer, nullable=False)
    delivery_fee_bdt: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    stock: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    requires_refill: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    requires_prescription: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    specs: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
