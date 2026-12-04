
from unittest.mock import MagicMock

import pytest

from app.services.auth.api_key_service import (
    authenticate_api_key,
    API_KEY_QUERY
)


@pytest.fixture
def mock_db():
    return MagicMock()


def test_valid_api_key(mock_db):

    mock_db.execute.return_value.mappings.return_value.first.return_value = {
        "apiKeyId": 1,
        "clientId": 10,
        "client_name": "bizworldusa",
        "featureId": 2,
        "daily_limit": 1000,
        "monthly_limit": 20000
    }

    result = authenticate_api_key(
        mock_db,
        "test_api_key"
    )

    assert result is not None
    assert result["client_name"] == "bizworldusa"
    assert result["client_id"] == 10
    assert result["feature_id"] == 2


def test_invalid_api_key(mock_db):

    mock_db.execute.return_value.mappings.return_value.first.return_value = None

    result = authenticate_api_key(
        mock_db,
        "invalid_key"
    )

    assert result is None


def test_empty_api_key(mock_db):

    result = authenticate_api_key(mock_db, "")

    assert result is None
    mock_db.execute.assert_not_called()


def test_api_key_is_parameterized(mock_db):

    mock_db.execute.return_value.mappings.return_value.first.return_value = None

    authenticate_api_key(
        mock_db,
        "test_api_key"
    )

    args, kwargs = mock_db.execute.call_args

    assert args[0] == API_KEY_QUERY
    assert args[1] == {"api_key": "test_api_key"}


def test_inactive_records_are_filtered():

    query = str(API_KEY_QUERY)

    assert "cak.isActive = 1" in query
    assert "c.isActive = 1" in query
    assert "INNER JOIN dbo.Clients" in query
