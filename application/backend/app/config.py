from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = BASE_DIR / "templates"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    api_host: str = "127.0.0.1"
    api_port: int = 8000
    conf_threshold: float = 0.25
    yolo_model_path: str = ""
    skip_yolo: bool = True
    upload_dir: Path = BASE_DIR / "uploads"
    session_ttl_seconds: int = 3600
    link_max_factor: float = 4.5
    tikz_width: float = 10.0
    tikz_height: float = 6.0


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
