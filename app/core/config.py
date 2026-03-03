import os

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "ai-scoring-service")

    # JSON archive (incoming payload + computed result)
    JSON_ARCHIVE_DIR: str = os.getenv("JSON_ARCHIVE_DIR", "data/json_archive")

    # TCP server (we receive JSON from NestJS)
    TCP_LISTEN_HOST: str = os.getenv("TCP_LISTEN_HOST", "0.0.0.0")
    TCP_LISTEN_PORT: int = int(os.getenv("TCP_LISTEN_PORT", "9100"))
    TCP_READ_TIMEOUT_SEC: float = float(os.getenv("TCP_READ_TIMEOUT_SEC", "10"))

    # Scoring behavior
    SCORE_THRESHOLD: int = int(os.getenv("SCORE_THRESHOLD", "50"))
    INACTIVITY_DAYS_LIMIT: int = int(os.getenv("INACTIVITY_DAYS_LIMIT", "30"))

    # Matching behavior
    MATCHING_PROFILE_WEIGHT: float = float(os.getenv("MATCHING_PROFILE_WEIGHT", "0.3"))

    # Service security
    API_KEY: str = os.getenv("API_KEY", "")
    ENFORCE_API_KEY: bool = os.getenv("ENFORCE_API_KEY", "false").lower() in {"1", "true", "yes", "on"}

    # Runtime behavior
    ENABLE_TCP_SERVER: bool = os.getenv("ENABLE_TCP_SERVER", "true").lower() in {"1", "true", "yes", "on"}

settings = Settings()
