from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency for FastAPI routes to get DB session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables"""
    import logging
    from pathlib import Path
    logger = logging.getLogger(__name__)

    # Log database location
    db_path = settings.database_url.replace("sqlite:///", "")
    logger.info(f"Database URL: {settings.database_url}")
    logger.info(f"Database path: {db_path}")

    # Check if database file exists
    if db_path.startswith("/"):
        db_file = Path(db_path)
        if db_file.exists():
            logger.info(f"✓ Database file exists: {db_file} (size: {db_file.stat().st_size} bytes)")
        else:
            logger.info(f"⚠ Database file does not exist yet: {db_file}")

    # Check what create_all will do
    from sqlalchemy import inspect
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    logger.info(f"Existing tables before create_all: {existing_tables}")

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized (create_all completed)")

    # Run migrations for Phase 2 columns (if needed)
    _migrate_phase2_columns(logger)

    # Log table counts after init
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    logger.info(f"Database tables: {tables}")

    # Count repos
    from .models import Repo
    db = SessionLocal()
    try:
        repo_count = db.query(Repo).count()
        logger.info(f"Repositories in database: {repo_count}")
    finally:
        db.close()


def _migrate_phase2_columns(logger):
    """Add Phase 1 & 2 columns to existing items table if they don't exist"""
    import sqlite3

    # Only run for SQLite databases
    if "sqlite" not in settings.database_url:
        return

    db_path = settings.database_url.replace("sqlite:///", "")

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check existing columns
        cursor.execute("PRAGMA table_info(items)")
        existing_columns = {row[1] for row in cursor.fetchall()}

        migrations_applied = []

        # Add notes if missing (Phase 1)
        if 'notes' not in existing_columns:
            logger.info("Adding notes column to items table...")
            cursor.execute("ALTER TABLE items ADD COLUMN notes TEXT")
            migrations_applied.append('notes')

        # Add download_count if missing (Phase 2)
        if 'download_count' not in existing_columns:
            logger.info("Adding download_count column to items table...")
            cursor.execute("ALTER TABLE items ADD COLUMN download_count INTEGER DEFAULT 0")
            migrations_applied.append('download_count')

        # Add print_count if missing (Phase 2)
        if 'print_count' not in existing_columns:
            logger.info("Adding print_count column to items table...")
            cursor.execute("ALTER TABLE items ADD COLUMN print_count INTEGER DEFAULT 0")
            migrations_applied.append('print_count')

        # Add merged_with_item_id if missing (Phase 2)
        if 'merged_with_item_id' not in existing_columns:
            logger.info("Adding merged_with_item_id column to items table...")
            cursor.execute("ALTER TABLE items ADD COLUMN merged_with_item_id TEXT")
            migrations_applied.append('merged_with_item_id')

        conn.commit()
        conn.close()

        if migrations_applied:
            logger.info(f"✓ Database migration complete. Added columns: {', '.join(migrations_applied)}")
        else:
            logger.info("✓ Database migration skipped - all columns already exist")

    except Exception as e:
        logger.error(f"Database migration failed: {e}")
        # Don't raise - let the app continue even if migration fails
