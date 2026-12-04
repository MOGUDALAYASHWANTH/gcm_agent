import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, text
from sqlalchemy.dialects.mssql import DATETIME2, UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Visitor(Base):
    __tablename__ = "Visitors"
    __table_args__ = (
        UniqueConstraint(
            "clientId", "visitorId",
            name="UQ_Visitors_Client_Visitor",
        ),
        {"schema": "gcm_agent"},
    )

    visitorId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        ForeignKey("dbo.Clients.clientId"),
        nullable=False,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    lastSeenAt: Mapped[datetime] = mapped_column(
        DATETIME2(3), nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )

    isActive: Mapped[bool] = mapped_column(
        Boolean, nullable=False,
        server_default=text("1"),
    )