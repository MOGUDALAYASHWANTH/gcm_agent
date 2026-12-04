import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Unicode,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER


class Message(Base):
    __tablename__ = "Messages"
    __table_args__ = (
        ForeignKeyConstraint(
            ["clientId", "conversationId"],
            [
                "gcm_agent.Conversations.clientId",
                "gcm_agent.Conversations.conversationId",
            ],
            name="FK_Messages_Conversations",
        ),
        CheckConstraint(
            "role IN ('USER', 'ASSISTANT')",
            name="CK_Messages_Role",
        ),
        CheckConstraint(
            "messageType IN ('TEXT', 'VOICE')",
            name="CK_Messages_Type",
        ),
        CheckConstraint(
            "LEN(content) > 0",
            name="CK_Messages_Content",
        ),
        Index(
            "IX_Messages_Conversation_History",
            "clientId", "conversationId", "createdAt", "messageId",
        ),
        {"schema": "gcm_agent"},
    )

    messageId: Mapped[uuid.UUID] = mapped_column(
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

    role: Mapped[str] = mapped_column(
        NVARCHAR(20),
        nullable=False,
    )

    messageType: Mapped[str] = mapped_column(
        NVARCHAR(20),
        nullable=False,
        server_default=text("'TEXT'"),
    )

    content: Mapped[str] = mapped_column(
        NVARCHAR(None), nullable=False,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )