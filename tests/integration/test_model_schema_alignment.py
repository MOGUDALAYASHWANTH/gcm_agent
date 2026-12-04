import pytest
from sqlalchemy import inspect

from app.database.connection import engine
from app.models import (
    User,
    Visitor,
    VisitorSession,
    Conversation,
    Message,
    VoiceInteraction,
)


MODELS = [
    User,
    Visitor,
    VisitorSession,
    Conversation,
    Message,
    VoiceInteraction,
]


@pytest.fixture(scope="module")
def db_inspector():
    return inspect(engine)


def test_all_database_tables_exist(db_inspector):
    actual_tables = set(
        db_inspector.get_table_names(schema="gcm_agent")
    )

    for model in MODELS:
        assert model.__tablename__ in actual_tables, (
            f"Missing database table: {model.__tablename__}"
        )


@pytest.mark.parametrize(
    "model",
    MODELS,
    ids=lambda model: model.__tablename__,
)
def test_model_columns_exist_in_database(db_inspector, model):
    actual_columns = {
        column["name"]
        for column in db_inspector.get_columns(
            model.__tablename__,
            schema="gcm_agent",
        )
    }

    model_columns = set(model.__table__.columns.keys())

    missing_columns = model_columns - actual_columns

    assert not missing_columns, (
        f"{model.__tablename__} is missing columns: {missing_columns}"
    )


def test_print_database_column_definitions(db_inspector):
    for model in MODELS:
        print(f"\n--- {model.__tablename__} ---")

        actual_columns = db_inspector.get_columns(
            model.__tablename__,
            schema="gcm_agent",
        )

        model_columns = model.__table__.columns

        for column in actual_columns:
            name = column["name"]

            print(
                f"{name}: "
                f"DB type={column['type']}, "
                f"Model type={model_columns[name].type}, "
                f"Nullable={column['nullable']}"
            )