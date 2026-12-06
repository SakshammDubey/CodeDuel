from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CodeDuel"

    debug: bool = False

    secret_key: str  

    allowed_origins: str = "http://localhost:5173"

    database_url: str = "sqlite:///./codeduel.db"

    token_expire_days: int = 30

    model_config = SettingsConfigDict(env_file=".env")

    match_seconds_override: int | None = None

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()