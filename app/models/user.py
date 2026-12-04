import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR, UNIQUEIDENTIFIER

class User(Base):
    __tablename__ = "Users"
    __table_args__ = (
        UniqueConstraint(
            "clientId",
            "userId",
            name="UQ_Users_Client_User",
        ),
        UniqueConstraint(
            "clientId",
            "externalUserId",
            name="UQ_Users_Client_ExternalUser",
        ),
        {"schema": "gcm_agent"},
    )

    userId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        primary_key=True,
        server_default=text("NEWSEQUENTIALID()"),
    )

    clientId: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER,
        ForeignKey("dbo.Clients.clientId"),
        nullable=False,
    )

    externalUserId: Mapped[str] = mapped_column(
        NVARCHAR(255),
        nullable=False,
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

    isActive: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("1"),
    )