import pytest
from app.models import Repo, Item, Job, RepoType, AuthType, JobType, JobStatus


def test_create_repo(db_session):
    """Test creating a repository"""
    repo = Repo(
        name="Test Repo",
        repo_url="https://github.com/test/repo.git",
        repo_type=RepoType.READ,
        auth_type=AuthType.NONE,
        local_path="/tmp/test_repo"
    )
    db_session.add(repo)
    db_session.commit()

    assert repo.id is not None
    assert repo.name == "Test Repo"
    assert repo.repo_type == RepoType.READ
    assert repo.auth_type == AuthType.NONE


def test_create_item(db_session, sample_repo):
    """Test creating an item"""
    item = Item(
        id="gear-holder",
        repo_id=sample_repo.id,
        title="Gear Holder",
        description="Holder for gears",
        tags_json='["tool", "garage"]',
        stl_path="items/gear-holder/model.stl",
        meta_path="items/gear-holder/meta.json"
    )
    db_session.add(item)
    db_session.commit()

    assert item.id == "gear-holder"
    assert item.title == "Gear Holder"
    assert item.repo_id == sample_repo.id


def test_item_repo_relationship(db_session, sample_repo, sample_item):
    """Test the relationship between Item and Repo"""
    assert sample_item.repo.id == sample_repo.id
    assert sample_repo.items[0].id == sample_item.id


def test_create_job(db_session):
    """Test creating a job"""
    job = Job(
        type=JobType.REPO_SYNC,
        status=JobStatus.QUEUED,
        payload_json='{"repo_id": 1}'
    )
    db_session.add(job)
    db_session.commit()

    assert job.id is not None
    assert job.type == JobType.REPO_SYNC
    assert job.status == JobStatus.QUEUED


def test_job_add_log(db_session):
    """Test adding log to job"""
    job = Job(
        type=JobType.REPO_SYNC,
        status=JobStatus.RUNNING
    )
    db_session.add(job)
    db_session.commit()

    job.add_log("Starting sync")
    job.add_log("Clone completed")

    assert "Starting sync" in job.log_text
    assert "Clone completed" in job.log_text
    assert job.log_text.count("\n") >= 2  # At least 2 lines
