"""Environment-based application configuration."""

from dataclasses import dataclass
import os

SESSION_MAX_AGE = 10800  # 3 hours in seconds


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    database_url: str
    session_secret: str
    env: str

    @property
    def is_production(self) -> bool:
        """Return True when running with ENV=production."""
        return self.env == "production"


def load_settings() -> Settings:
    """Load and validate required settings from the environment."""
    session_secret = os.environ.get("SESSION_SECRET", "").strip()
    if not session_secret:
        raise RuntimeError(
            "SESSION_SECRET environment variable is required and cannot be empty."
        )

    database_url = (
        os.environ.get("DATABASE_URL", "").strip() or "sqlite:///./local.db"
    )
    env = os.environ.get("ENV", "development").strip().lower()

    return Settings(
        database_url=database_url,
        session_secret=session_secret,
        env=env,
    )
