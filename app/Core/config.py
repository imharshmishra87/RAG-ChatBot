from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    algorithm: str = "HS256"
    secret_key: str
    access_token_time: int = 15
    refresh_token_time: int = 7
    database_url: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    cors_origins: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def sync_database_url(self) -> str:
        if self.database_url and self.database_url.startswith("postgres://"):
            return self.database_url.replace("postgres://", "postgresql://", 1)
        return self.database_url or ""


settings = Settings()
