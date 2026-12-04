
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mssql import (
    DATETIME2,
    NVARCHAR,
    UNIQUEIDENTIFIER,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class KnowledgeChunk(Base):
    __tablename__ = "KnowledgeChunks"

    __table_args__ = (
        UniqueConstraint(
            "clientId",
            "documentId",
            "chunkIndex",
            name="UQ_KnowledgeChunks_Client_Document_Chunk",
        ),
        CheckConstraint(
            "LEN(content) > 0",
            name="CK_KnowledgeChunks_Content",
        ),
        Index(
            "IX_KnowledgeChunks_Client_Document",
            "clientId",
            "documentId",
        ),
        Index(
            "IX_KnowledgeChunks_Client_Chunk",
            "clientId",
            "chunkId",
        ),
        {"schema": "gcm_agent"},
    )

    chunkId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        ForeignKey("dbo.Clients.clientId"),
        nullable=False,
    )

    documentId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        nullable=False,
    )

    documentName: Mapped[str] = mapped_column(
        NVARCHAR(255),
        nullable=False,
    )

    chunkIndex: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        NVARCHAR(None),
        nullable=False,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )
