
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.api_key_service import authenticate_api_key
from app.core.config import settings


def get_current_client(
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key"
    ),
    db: Session = Depends(get_db)
) -> dict:

    client = authenticate_api_key(db, x_api_key)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )

    return client






def get_web_chat_client(
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key"
    ),
    db: Session = Depends(get_db)
) -> dict:

    # Prefer an explicitly supplied API key.
    # Browser requests will use the server-side configured key.
    api_key = x_api_key or settings.WEB_CHAT_API_KEY

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Web chatbot authentication is not configured"
        )

    client = authenticate_api_key(db, api_key)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid web chatbot API key"
        )

    return client


