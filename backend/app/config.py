from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    RIOT_MODE: str = "mock"
    SESSION_SECRET: str
    ADMIN_TOKEN: str
    DB_URL: str = "sqlite:///./ryokai.db"
    ADS_ENABLED: bool = True

    class Config:
        env_file = ".env"

settings = Settings()
