from app.models.user import User


def test_user_model_table_name():
    assert User.__tablename__ == "Users"


def test_user_model_schema():
    assert User.__table__.schema == "gcm_agent"


def test_user_model_columns():
    expected = {
        "userId",
        "clientId",
        "externalUserId",
        "createdAt",
        "updatedAt",
        "isActive",
    }

    assert expected.issubset(set(User.__table__.columns.keys()))