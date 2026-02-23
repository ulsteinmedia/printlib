from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pathlib import Path

from ..database import get_db
from ..models import Repo, RepoType, SyncStatus
from ..schemas import RepoCreate, RepoUpdate, RepoResponse, RepoStatus
from ..config import settings
from ..job_queue import job_queue
from ..models import JobType
from ..git_engine import GitEngine

router = APIRouter(prefix="/api/repos", tags=["repos"])


@router.get("", response_model=List[RepoResponse])
def list_repos(db: Session = Depends(get_db)):
    """List all repositories"""
    repos = db.query(Repo).all()
    return repos


@router.post("", response_model=RepoResponse, status_code=status.HTTP_201_CREATED)
def create_repo(repo_data: RepoCreate, db: Session = Depends(get_db)):
    """Create a new repository"""

    # Generate local path
    repos = db.query(Repo).count()
    local_path = str(settings.repos_dir / f"repo_{repos + 1}")

    # Create repo entry
    repo = Repo(
        name=repo_data.name,
        repo_url=repo_data.repo_url,
        repo_type=repo_data.repo_type,
        auth_type=repo_data.auth_type,
        local_path=local_path,
        default_branch=repo_data.default_branch,
        sync_mode=repo_data.sync_mode,
        sync_interval_minutes=repo_data.sync_interval_minutes,
        lfs_enabled=1 if repo_data.lfs_enabled else 0,
    )

    # Store credentials (in production, encrypt these)
    if repo_data.token:
        repo.token_ref = repo_data.token

    db.add(repo)
    db.commit()
    db.refresh(repo)

    # Save SSH key after commit so we have repo.id
    if repo_data.ssh_key:
        ssh_keys_dir = settings.data_dir / "ssh_keys"
        ssh_keys_dir.mkdir(parents=True, exist_ok=True)
        try:
            ssh_keys_dir.chmod(0o700)
        except (OSError, NotImplementedError):
            pass  # Windows doesn't support chmod

        ssh_key_path = ssh_keys_dir / f"repo_{repo.id}_key"
        ssh_key_path.write_text(repo_data.ssh_key)
        try:
            ssh_key_path.chmod(0o600)  # SSH requires strict permissions
        except (OSError, NotImplementedError):
            pass  # Windows doesn't support chmod

        repo.ssh_key_ref = str(ssh_key_path)
        db.commit()
        db.refresh(repo)

    # Schedule initial sync
    job_queue.enqueue(JobType.REPO_SYNC, {"repo_id": repo.id})

    # Schedule periodic sync if enabled
    if repo.sync_mode == "interval":
        job_queue.schedule_repo_sync(repo.id, repo.sync_interval_minutes)

    return repo


@router.get("/{repo_id}", response_model=RepoResponse)
def get_repo(repo_id: int, db: Session = Depends(get_db)):
    """Get a repository by ID"""
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo


@router.patch("/{repo_id}", response_model=RepoResponse)
def update_repo(repo_id: int, repo_data: RepoUpdate, db: Session = Depends(get_db)):
    """Update a repository"""
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    # Update fields
    if repo_data.name is not None:
        repo.name = repo_data.name
    if repo_data.repo_url is not None:
        repo.repo_url = repo_data.repo_url
    if repo_data.auth_type is not None:
        repo.auth_type = repo_data.auth_type
    if repo_data.token is not None:
        repo.token_ref = repo_data.token
    if repo_data.ssh_key is not None:
        # Save SSH key to secure location
        ssh_keys_dir = settings.data_dir / "ssh_keys"
        ssh_keys_dir.mkdir(parents=True, exist_ok=True)
        try:
            ssh_keys_dir.chmod(0o700)
        except (OSError, NotImplementedError):
            pass

        ssh_key_path = ssh_keys_dir / f"repo_{repo.id}_key"
        ssh_key_path.write_text(repo_data.ssh_key)
        try:
            ssh_key_path.chmod(0o600)
        except (OSError, NotImplementedError):
            pass

        repo.ssh_key_ref = str(ssh_key_path)
    if repo_data.default_branch is not None:
        repo.default_branch = repo_data.default_branch
    if repo_data.sync_mode is not None:
        repo.sync_mode = repo_data.sync_mode

        # Update scheduled sync
        if repo_data.sync_mode == "interval":
            job_queue.schedule_repo_sync(repo.id, repo.sync_interval_minutes)
        else:
            job_queue.unschedule_repo_sync(repo.id)

    if repo_data.sync_interval_minutes is not None:
        repo.sync_interval_minutes = repo_data.sync_interval_minutes

        # Reschedule if in interval mode
        if repo.sync_mode == "interval":
            job_queue.schedule_repo_sync(repo.id, repo.sync_interval_minutes)

    if repo_data.lfs_enabled is not None:
        repo.lfs_enabled = 1 if repo_data.lfs_enabled else 0

    db.commit()
    db.refresh(repo)
    return repo


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repo(repo_id: int, db: Session = Depends(get_db)):
    """Delete a repository"""
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    # Unschedule sync
    job_queue.unschedule_repo_sync(repo.id)

    # Clean up SSH key if it exists
    if repo.ssh_key_ref:
        ssh_key_path = Path(repo.ssh_key_ref)
        if ssh_key_path.exists():
            ssh_key_path.unlink()

    # Delete from database (cascade will delete items)
    db.delete(repo)
    db.commit()

    # Optionally delete local files
    # (For MVP, we keep files for safety)

    return None


@router.post("/{repo_id}/sync", status_code=status.HTTP_202_ACCEPTED)
def sync_repo(repo_id: int, db: Session = Depends(get_db)):
    """Trigger manual sync for a repository"""
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    # Enqueue sync job
    job_id = job_queue.enqueue(JobType.REPO_SYNC, {"repo_id": repo_id})

    return {"message": "Sync job enqueued", "job_id": job_id}


@router.get("/{repo_id}/status", response_model=RepoStatus)
def get_repo_status(repo_id: int, db: Session = Depends(get_db)):
    """Get repository git status"""
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    repo_path = Path(repo.local_path)

    if not repo_path.exists() or not (repo_path / ".git").exists():
        return RepoStatus(
            repo_id=repo.id,
            current_commit=None,
            is_dirty=False,
            last_sync_at=repo.last_sync_at,
            last_sync_status=repo.last_sync_status
        )

    try:
        git_engine = GitEngine(repo_path)
        commit_hash, is_dirty = git_engine.status()

        return RepoStatus(
            repo_id=repo.id,
            current_commit=commit_hash,
            is_dirty=is_dirty,
            last_sync_at=repo.last_sync_at,
            last_sync_status=repo.last_sync_status
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get repo status: {e}")
