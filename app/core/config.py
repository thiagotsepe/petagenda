from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )
    database_url: str
    secret_key: str
    access_token_expire_minutes: int = 30
    first_manager_name: str | None = None
    first_manager_email: str | None = None
    first_manager_password: str | None = None


settings = Settings()  # type: ignore
