
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "GCM_AGENT"
    APP_ENV: str = "development"
    DEBUG: bool = True

    API_V1_PREFIX: str = "/api/v1"

    # Database
    DB_SERVER: str
    DB_NAME: str = "aigcm"

    DB_USERNAME: str | None = None
    DB_PASSWORD: str | None = None

    DB_DRIVER: str = "ODBC Driver 18 for SQL Server"
    DB_ENCRYPT: str = "yes"
    DB_TRUST_SERVER_CERTIFICATE: bool = True

    DB_CONNECTION_TIMEOUT: int = 30

    DB_SCHEMA: str = "gcm_agent"

    # Authentication mode
    DB_AUTH_MODE: Literal["windows", "sql"] = "windows"



    # Browser chatbot authentication
    WEB_CHAT_API_KEY: str | None = None

    # Redis (optional for future)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # AI providers
    STT_PROVIDER: str = "faster_whisper"
    LLM_PROVIDER: str = "self_hosted"
    TTS_PROVIDER: str = "indic_tts"

    # Logging
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )




    @property
    def database_url(self):
        query = {
            "driver": self.DB_DRIVER,
            "Encrypt": self.DB_ENCRYPT,
            "TrustServerCertificate": (
                "yes" if self.DB_TRUST_SERVER_CERTIFICATE else "no"
            ),
            "Connection Timeout": str(self.DB_CONNECTION_TIMEOUT),
        }

        if self.DB_AUTH_MODE == "windows":
            return URL.create(
                "mssql+pyodbc",
                host=self.DB_SERVER,
                database=self.DB_NAME,
                query=query,
            )

        return URL.create(
            "mssql+pyodbc",
            username=self.DB_USERNAME,
            password=self.DB_PASSWORD,
            host=self.DB_SERVER,
            database=self.DB_NAME,
            query=query,
        )


settings = Settings()
