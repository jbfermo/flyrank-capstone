from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    database_url: str = "postgresql+psycopg://app:app@localhost:5432/app"
    gemini_api_key: str = ""
    vision_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-001"
    similarity_threshold: float = 0.60  # placeholder until tuned on eval data
    min_confidence: float = 0.70
    daily_call_budget: int = 200
    seconds_between_calls: float = 6
    image_dir: str = "data/images"
    # Paid list price in USD per 1M tokens, logged as an estimate (free tier bills $0)
    price_input_per_m: float = 0.30
    price_output_per_m: float = 2.50
    price_embedding_per_m: float = 0.15


settings = Settings()
