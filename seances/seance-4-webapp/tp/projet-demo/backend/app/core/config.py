from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    jwt_secret: SecretStr
    jwt_expire_minutes: int = 60
    sql_echo: bool = False
    test_database_url: str | None = None

    model_config = SettingsConfigDict(extra="ignore")


settings = Settings()
