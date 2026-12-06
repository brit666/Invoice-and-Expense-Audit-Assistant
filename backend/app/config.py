from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./dev.db"
    JWT_SECRET: str = "dev"
    SEED_PASSWORD: str = "demo-pass-123"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    UPLOAD_DIR: str = "/data/uploads"


settings = Settings()
