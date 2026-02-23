"""Application configuration via environment variables."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    app_name: str = "SAM API"
    app_version: str = "0.1.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # Path to sam-model/benchmarks/data/ directory
    sam_bench_data_dir: str = str(
        Path(__file__).resolve().parent.parent.parent
        / "sam-model"
        / "benchmarks"
        / "data"
    )

    # Inference defaults
    default_backend: str = "baseline"
    default_model: str = "heuristic"

    # Auth
    require_auth: bool = False
    admin_api_key: str = ""

    # Rate limiting
    rate_limit_enabled: bool = True

    # File paths (relative to sam-api root)
    api_keys_path: str = str(
        Path(__file__).resolve().parent.parent / "data" / "api_keys.json"
    )
    usage_log_path: str = str(
        Path(__file__).resolve().parent.parent / "data" / "usage.json"
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
