from enum import StrEnum
from typing import Any

from sqlalchemy import Boolean, Enum, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class TestCategory(StrEnum):
    BLOOD = "blood"
    HORMONE = "hormone"
    CARDIAC = "cardiac"
    IMAGING = "imaging"
    URINE = "urine"


class DiagnosticTest(Base, TimestampMixin):
    __tablename__ = "diagnostic_tests"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(160), unique=True, index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    category: Mapped[TestCategory] = mapped_column(
        Enum(TestCategory, name="test_category", native_enum=False),
        index=True,
        nullable=False,
    )
    price_bdt: Mapped[int] = mapped_column(Integer, nullable=False)
    fasting_hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sample_type: Mapped[str] = mapped_column(String(80), nullable=False)
    report_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    home_collection: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
