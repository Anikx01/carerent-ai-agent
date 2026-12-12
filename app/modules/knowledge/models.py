from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class KnowledgeSource(StrEnum):
    POLICY = "policy"
    EQUIPMENT = "equipment"
    DIAGNOSTIC = "diagnostic"


class KnowledgeChunk(Base, TimestampMixin):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[KnowledgeSource] = mapped_column(
        Enum(KnowledgeSource, name="knowledge_source", native_enum=False),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)
