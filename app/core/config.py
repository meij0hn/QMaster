from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/q_master"

    # Migration + seed otomatis saat startup (lifespan); matikan dengan env
    # AUTO_MIGRATE=false / AUTO_SEED=false
    auto_migrate: bool = True
    auto_seed: bool = True

    jwt_secret_key: str = "change-me-in-production-min-32-characters!"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7


settings = Settings()
