
from sqlalchemy import text
from sqlalchemy.orm import Session


API_KEY_QUERY = text("""
    SELECT TOP (1)
        cak.apiKeyId,
        cak.clientId,
        c.client_name,
        cak.featureId,
        cak.daily_limit,
        cak.monthly_limit
    FROM dbo.ClientApiKeys AS cak
    INNER JOIN dbo.Clients AS c
        ON cak.clientId = c.clientId
    WHERE cak.api_key = :api_key
      AND cak.isActive = 1
      AND c.isActive = 1
""")


def authenticate_api_key(
    db: Session,
    api_key: str
) -> dict | None:
    """
    Authenticate an API key and resolve its client identity.

    Returns client authentication information if valid.
    Returns None if the key or client is inactive or unknown.
    """

    if not isinstance(api_key, str) or not api_key.strip():
        return None

    result = db.execute(
        API_KEY_QUERY,
        {"api_key": api_key}
    )

    row = result.mappings().first()

    if row is None:
        return None

    return {
        "api_key_id": row["apiKeyId"],
        "client_id": row["clientId"],
        "client_name": row["client_name"],
        "feature_id": row["featureId"],
        "daily_limit": row["daily_limit"],
        "monthly_limit": row["monthly_limit"]
    }
