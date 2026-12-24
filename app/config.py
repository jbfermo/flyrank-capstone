from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://app:app@localhost:5432/app"
    gemini_api_key: str = ""
    vision_model: str = ""
    embedding_model: str = ""
    similarity_threshold: float = 0.60  # placeholder until tuned on eval data
    min_confidence: float = 0.70
    daily_call_budget: int = 200


settings = Settings()
