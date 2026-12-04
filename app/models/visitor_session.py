import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    LargeBinary,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

from sqlalchemy.dialects.mssql import (
    DATETIME2,
    UNIQUEIDENTIFIER,
    VARBINARY,
)

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    LargeBinary,
    UniqueConstraint,
    text,
)

class VisitorSession(Base):
    __tablename__ = "VisitorSessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["clientId", "visitorId"],
            ["gcm_agent.Visitors.clientId", "gcm_agent.Visitors.visitorId"],
            name="FK_VisitorSessions_Visitors",
        ),
        UniqueConstraint(
            "sessionTokenHash",
            name="UQ_VisitorSessions_TokenHash",
        ),
        CheckConstraint(
            "expiresAt > createdAt",
            name="CK_VisitorSessions_Expiry",
        ),
        {"schema": "gcm_agent"},
    )

    sessionId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        ForeignKey("dbo.Clients.clientId"),
        nullable=False,
    )

    visitorId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        nullable=False,
    )

    sessionTokenHash: Mapped[bytes] = mapped_column(
        VARBINARY(32),
        nullable=False,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    expiresAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
    )

    lastActivityAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    isActive: Mapped[bool] = mapped_column(
        Boolean, nullable=False,
        server_default=text("1"),
    )