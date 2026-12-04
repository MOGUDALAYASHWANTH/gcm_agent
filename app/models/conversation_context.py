import uuid
from datetime import datetime

from sqlalchemy import (
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ConversationContext(Base):
    __tablename__ = "ConversationContext"

    __table_args__ = (
        ForeignKeyConstraint(
            ["clientId", "conversationId"],
            [
                "gcm_agent.Conversations.clientId",
                "gcm_agent.Conversations.conversationId",
            ],
            name="FK_ConversationContext_Conversations",
        ),
        UniqueConstraint(
            "clientId",
            "conversationId",
            name="UQ_ConversationContext_Client_Conversation",
        ),
        Index(
            "IX_ConversationContext_Conversation",
            "clientId",
            "conversationId",
        ),
        {"schema": "gcm_agent"},
    )

    contextId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        nullable=False,
    )

    conversationId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        nullable=False,
    )

    pendingClarification: Mapped[str | None] = mapped_column(
        NVARCHAR(50),
        nullable=True,
    )

    entity: Mapped[str | None] = mapped_column(
        NVARCHAR(100),
        nullable=True,
    )

    matchedIntentsJson: Mapped[str | None] = mapped_column(
        NVARCHAR(None),
        nullable=True,
    )

    originalMessage: Mapped[str | None] = mapped_column(
        NVARCHAR(None),
        nullable=True,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    updatedAt: Mapped[datetime] = mapped_column(
        DATETIME2(3),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )