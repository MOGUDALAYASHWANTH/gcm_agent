
from sqlalchemy import text

from app.database.connection import engine


def test_gcm_agent_schema():
    query = text("""
        SELECT
            DB_NAME() AS database_name,
            USER_NAME() AS database_user,
            SCHEMA_ID('gcm_agent') AS schema_id,
            HAS_PERMS_BY_NAME(
                DB_NAME(),
                'DATABASE',
                'CREATE TABLE'
            ) AS can_create_table,
            HAS_PERMS_BY_NAME(
                'gcm_agent',
                'SCHEMA',
                'ALTER'
            ) AS can_alter_schema;
    """)

    with engine.connect() as connection:
        result = connection.execute(query)
        row = result.fetchone()

        print("\n========== GCM_AGENT SCHEMA CHECK ==========")
        print("Database:", row.database_name)
        print("Database User:", row.database_user)
        print("Schema ID:", row.schema_id)
        print("CREATE TABLE Permission:", row.can_create_table)
        print("SCHEMA ALTER Permission:", row.can_alter_schema)
        print("============================================")

        assert row.database_name == "aigcm"
        assert row.schema_id is not None
