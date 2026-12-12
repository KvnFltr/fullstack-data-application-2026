from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    sql_echo: bool = False
    test_database_url: str | None = None

    model_config = SettingsConfigDict(extra="ignore")


settings = Settings()
