from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    database_url: str = "sqlite:////data/printlib.db"
    data_dir: Path = Path("/data")
    repos_dir: Path = Path("/share/printlib/repos")
    cache_dir: Path = Path("/data/cache")
    secret_key: str = "dev-secret-key-change-in-production"
    allow_standalone_auth: bool = False
    log_level: str = "INFO"

    # CORS settings
    cors_origins: list[str] = ["*"]

    # Thumbnail settings
    thumbnail_size: int = 512

    # Sync settings
    default_sync_interval_minutes: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        import logging
        logger = logging.getLogger(__name__)

        try:
            logger.info(f"Creating data_dir: {self.data_dir}")
            self.data_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"✓ Created data_dir: {self.data_dir}")

            logger.info(f"Creating repos_dir: {self.repos_dir}")
            self.repos_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"✓ Created repos_dir: {self.repos_dir}")

            logger.info(f"Creating cache_dir: {self.cache_dir}")
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"✓ Created cache_dir: {self.cache_dir}")

            thumbs_dir = self.cache_dir / "thumbs"
            logger.info(f"Creating thumbs_dir: {thumbs_dir}")
            thumbs_dir.mkdir(exist_ok=True)
            logger.info(f"✓ Created thumbs_dir: {thumbs_dir}")
        except Exception as e:
            logger.error(f"Failed to create directories: {e}")
            raise


settings = Settings()
