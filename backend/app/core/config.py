from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    PROJECT_NAME: str = "Genshin Poker"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:123456@localhost:5432/genshin_poker"
    DATABASE_URL_SYNC: str = "postgresql://postgres:123456@localhost:5432/genshin_poker"
    REDIS_URL: str = "redis://localhost:6379/0"

    SECRET_KEY: str = "your-secret-key-change-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    BACKEND_CORS_ORIGINS: list[str] = ["*"]
    UVICORN_PORT: int = 8555
    AI_USE_LMSTUDIO: bool = False
    AI_LMSTUDIO_BASE_URL: str = "http://198.18.0.1:1234/v1"
    AI_LMSTUDIO_MODEL: str = "qwen2.5-3b-instruct"
    AI_LMSTUDIO_API_KEY: str = "lm-studio"
    AI_LMSTUDIO_TIMEOUT_SECONDS: float = 8.0
    AI_LMSTUDIO_MAX_TOKENS: int = 180

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
