
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.logging_config import logger


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800,
    connect_args={
        "timeout": settings.DB_CONNECTION_TIMEOUT
    }
)


def test_database_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            value = result.scalar_one()

            logger.info("SQL Server connection successful.")

            return value == 1

    except SQLAlchemyError:
        logger.exception("SQL Server connection failed.")
        raise
