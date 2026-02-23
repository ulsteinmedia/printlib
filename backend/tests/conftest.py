import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pathlib import Path
import tempfile
import shutil

from app.database import Base
from app.models import Repo, Item, Job


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def db_session():
    """Create a test database session"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestSessionLocal()

    yield session

    session.close()


@pytest.fixture
def sample_repo(db_session, temp_dir):
    """Create a sample repository"""
    repo = Repo(
        name="Test Repo",
        repo_url="https://github.com/test/repo.git",
        repo_type="read",
        auth_type="none",
        local_path=str(temp_dir / "repo_1"),
        default_branch="main",
        sync_mode="manual"
    )
    db_session.add(repo)
    db_session.commit()
    db_session.refresh(repo)

    return repo


@pytest.fixture
def sample_item(db_session, sample_repo):
    """Create a sample item"""
    item = Item(
        id="test-item",
        repo_id=sample_repo.id,
        title="Test Item",
        description="A test item",
        tags_json='["test", "sample"]',
        stl_path="items/test-item/model.stl",
        gcode_path="items/test-item/print.gcode",
        meta_path="items/test-item/meta.json"
    )
    db_session.add(item)
    db_session.commit()
    db_session.refresh(item)

    return item
