
from sqlalchemy import text

from app.database.connection import engine


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT
                    DB_NAME() AS database_name,
                    SCHEMA_ID('gcm_agent') AS schema_id
            """)
        )

        row = result.fetchone()

        print("\n========== DATABASE CONNECTION TEST ==========")
        print("Database Name:", row.database_name)
        print("GCM_AGENT Schema ID:", row.schema_id)
        print("Connection Status: SUCCESS")
        print("================================================")

        assert row.database_name == "aigcm"

        return True
