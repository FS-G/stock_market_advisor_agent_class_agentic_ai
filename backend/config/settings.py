from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env (data container)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    qdrant_url: str = ""
    qdrant_api_key: str = ""
    tavily_api_key: str = ""

    database_url: str = "postgresql+psycopg://stocks:stocks@localhost:5433/stocks"

    qdrant_verify_ssl: bool = True

    qdrant_collection: str = "stock_knowledge"
    embedding_model: str = "gemini-embedding-001"

    # Per-agent Gemini variants: pick a heavier model for reasoning-intensive
    # agents and a faster model for lighter classification-style work.
    research_model: str = "gemini-2.5-pro"
    analyst_model: str = "gemini-2.5-pro"
    technical_model: str = "gemini-2.5-flash"
    sentiment_model: str = "gemini-2.5-flash"
    critic_model: str = "gemini-2.5-flash"
    reporter_model: str = "gemini-2.5-pro"

    vector_size: int = 768
    top_k: int = 5

    chunk_size_chars: int = 2048
    chunk_overlap_chars: int = 256
    max_web_results: int = 5
    tavily_max_query_chars: int = 400
    max_gap_searches: int = 4
    max_loop_depth: int = 2

    # Self-reflection inside the Analyst agent: how many times it critiques and
    # refines its own valuation/risks before handing off (0 disables reflection).
    analyst_reflection_passes: int = 1
