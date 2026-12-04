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
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER

class VoiceInteraction(Base):
    __tablename__ = "VoiceInteractions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["clientId", "conversationId"],
            [
                "gcm_agent.Conversations.clientId",
                "gcm_agent.Conversations.conversationId",
            ],
            name="FK_VoiceInteractions_Conversations",
        ),
        ForeignKeyConstraint(
            ["clientId", "messageId"],
            [
                "gcm_agent.Messages.clientId",
                "gcm_agent.Messages.messageId",
            ],
            name="FK_VoiceInteractions_Messages",
        ),
        UniqueConstraint(
            "clientId", "messageId",
            name="UQ_VoiceInteractions_Message",
        ),
        CheckConstraint(
            "processingStatus IN "
            "('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="CK_VoiceInteractions_Status",
        ),
        CheckConstraint(
            "processingDurationMs IS NULL OR processingDurationMs >= 0",
            name="CK_VoiceInteractions_Duration",
        ),
        Index(
            "IX_VoiceInteractions_Conversation",
            "clientId", "conversationId", "createdAt",
        ),
        {"schema": "gcm_agent"},
    )

    voiceInteractionId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        nullable=False,
    )

    conversationId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER, nullable=False,
    )

    messageId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER, nullable=False,
    )

    audioFileReference: Mapped[str | None] = mapped_column(
        NVARCHAR(1000),
        nullable=True,
    )

    transcriptionText: Mapped[str | None] = mapped_column(
        NVARCHAR(None),
        nullable=True,
    )

    languageCode: Mapped[str | None] = mapped_column(
        NVARCHAR(20),
        nullable=True,
    )

    processingStatus: Mapped[str] = mapped_column(
        NVARCHAR(20),
        nullable=False,
        server_default=text("'PENDING'"),
    )
    processingDurationMs: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )