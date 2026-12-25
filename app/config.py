"""Runtime configuration, driven by environment variables."""

import os
from dataclasses import dataclass

DEFAULT_DB_PATH = "data/job_market.db"


@dataclass(frozen=True)
class Settings:
    app_name: str = "Realtime Job Market Pipeline"
    db_path: str = DEFAULT_DB_PATH


def get_settings() -> Settings:
    """Read settings fresh from the environment (JOB_MARKET_DB)."""
    return Settings(db_path=os.environ.get("JOB_MARKET_DB", DEFAULT_DB_PATH))
