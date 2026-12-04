import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    Unicode,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER


class Conversation(Base):
    __tablename__ = "Conversations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["clientId", "userId"],
            ["gcm_agent.Users.clientId", "gcm_agent.Users.userId"],
            name="FK_Conversations_Users",
        ),
        ForeignKeyConstraint(
            ["clientId", "visitorId"],
            ["gcm_agent.Visitors.clientId", "gcm_agent.Visitors.visitorId"],
            name="FK_Conversations_Visitors",
        ),
        UniqueConstraint(
            "clientId", "conversationId",
            name="UQ_Conversations_Client_Conversation",
        ),
        CheckConstraint(
            "(userId IS NOT NULL AND visitorId IS NULL) OR "
            "(userId IS NULL AND visitorId IS NOT NULL)",
            name="CK_Conversations_Owner",
        ),
        CheckConstraint(
            "sourceChannel IN ('TEXT', 'VOICE')",
            name="CK_Conversations_Channel",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'CLOSED', 'ARCHIVED')",
            name="CK_Conversations_Status",
        ),
        Index(
            "IX_Conversations_Client_User",
            "clientId", "userId",
        ),
        Index(
            "IX_Conversations_Client_Visitor",
            "clientId", "visitorId",
        ),
        {"schema": "gcm_agent"},
    )

    conversationId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        ForeignKey("dbo.Clients.clientId"),
        nullable=False,
    )

    userId: Mapped[uuid.UUID | None] = mapped_column(
        UNIQUEIDENTIFIER, nullable=True,
    )

    visitorId: Mapped[uuid.UUID | None] = mapped_column(
        UNIQUEIDENTIFIER, nullable=True,
    )

    sourceChannel: Mapped[str] = mapped_column(
        NVARCHAR(10),
        nullable=False,
        server_default=text("'TEXT'"),
    )

    status: Mapped[str] = mapped_column(
        NVARCHAR(20),
        nullable=False,
        server_default=text("'ACTIVE'"),
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    updatedAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    lastMessageAt: Mapped[datetime | None] = mapped_column(
        DATETIME2(3), nullable=True,
    )

    endedAt: Mapped[datetime | None] = mapped_column(
        DATETIME2(3), nullable=True,
    )