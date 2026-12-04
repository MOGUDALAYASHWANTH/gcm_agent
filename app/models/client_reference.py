from sqlalchemy import Column, Table
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER

from app.database.base import Base


clients_table = Table(
    "Clients",
    Base.metadata,
    Column(
        "clientId",
        UNIQUEIDENTIFIER,
        primary_key=True,
    ),
    schema="dbo",
    extend_existing=True,
)