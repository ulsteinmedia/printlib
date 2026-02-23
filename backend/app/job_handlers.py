import logging
from pathlib import Path
from sqlalchemy.orm import Session
from datetime import datetime

from .models import Job, Repo, Item, SyncStatus, JobType
from .git_engine import GitEngine, GitError
from .indexer import RepoIndexer
from .thumbnail import ThumbnailGenerator, needs_thumbnail
from .config import settings
from .print_connectors import printer_settings, PrintError

logger = logging.getLogger(__name__)


def handle_repo_sync(job: Job, payload: dict, db: Session):
    """Handle repository sync job"""
    repo_id = payload.get("repo_id")
    if not repo_id:
        raise ValueError("Missing repo_id in payload")

    job.add_log(f"Starting sync for repo {repo_id}")

    # Get repo
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise ValueError(f"Repo {repo_id} not found")

    job.add_log(f"Syncing repo: {repo.name}")

    repo_path = Path(repo.local_path)
    git_engine = GitEngine(repo_path)

    try:
        # Clone or pull
        if not repo_path.exists() or not (repo_path / ".git").exists():
            job.add_log("Repository not cloned yet, cloning...")

            # Get auth credentials
            token = None
            ssh_key = None
            if repo.auth_type.value == "token" and repo.token_ref:
                # In production, decrypt from secure storage
                # For MVP, we store it directly (not recommended for production)
                token = repo.token_ref

            if repo.auth_type.value == "ssh" and repo.ssh_key_ref:
                ssh_key = repo.ssh_key_ref

            git_engine.clone(repo.repo_url, token=token, ssh_key_path=ssh_key)
            job.add_log("Clone completed")
        else:
            job.add_log("Pulling latest changes...")

            token = None
            ssh_key = None
            if repo.auth_type.value == "token" and repo.token_ref:
                token = repo.token_ref
            if repo.auth_type.value == "ssh" and repo.ssh_key_ref:
                ssh_key = repo.ssh_key_ref

            new_commit = git_engine.pull(token=token, ssh_key_path=ssh_key)
            job.add_log(f"Pull completed. HEAD: {new_commit}")

        # Index repository
        job.add_log("Indexing repository...")
        indexer = RepoIndexer(db, repo)
        stats = indexer.index_repository()

        job.add_log(f"Indexing complete: {stats}")

        # Update repo sync status
        repo.last_sync_at = datetime.utcnow()
        repo.last_sync_status = SyncStatus.OK
        repo.last_sync_error = None
        db.commit()

        # Enqueue thumbnail generation for items that need it
        job.add_log("Checking for missing thumbnails...")
        items = db.query(Item).filter(Item.repo_id == repo_id).all()

        thumb_count = 0
        for item in items:
            cache_thumb_path = settings.cache_dir / "thumbs" / str(repo_id) / f"{item.id}.png"

            if needs_thumbnail(item.thumb_path, cache_thumb_path):
                # Import here to avoid circular dependency
                from .job_queue import job_queue
                job_queue.enqueue(
                    JobType.THUMB_GEN,
                    {"item_id": item.id, "repo_id": repo_id}
                )
                thumb_count += 1

        if thumb_count > 0:
            job.add_log(f"Enqueued {thumb_count} thumbnail generation jobs")

    except GitError as e:
        repo.last_sync_at = datetime.utcnow()
        repo.last_sync_status = SyncStatus.ERROR
        repo.last_sync_error = str(e)
        db.commit()
        raise


def handle_thumbnail_generation(job: Job, payload: dict, db: Session):
    """Handle thumbnail generation job"""
    item_id = payload.get("item_id")
    repo_id = payload.get("repo_id")

    if not item_id or not repo_id:
        raise ValueError("Missing item_id or repo_id in payload")

    job.add_log(f"Generating thumbnail for item {item_id}")

    # Get item
    item = db.query(Item).filter(Item.id == item_id, Item.repo_id == repo_id).first()
    if not item:
        raise ValueError(f"Item {item_id} not found")

    # Get repo
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise ValueError(f"Repo {repo_id} not found")

    # Determine STL path
    stl_path = Path(repo.local_path) / item.stl_path

    if not stl_path.exists():
        raise FileNotFoundError(f"STL file not found: {stl_path}")

    # Determine output path
    if repo.repo_type.value == "write":
        # For WRITE repos, save thumbnail in repo and commit
        output_path = Path(repo.local_path) / item.stl_path.replace(item.stl_path.split("/")[-1], "thumb.png")
    else:
        # For READ repos, save in cache
        cache_dir = settings.cache_dir / "thumbs" / str(repo_id)
        cache_dir.mkdir(parents=True, exist_ok=True)
        output_path = cache_dir / f"{item_id}.png"

    # Generate thumbnail
    job.add_log(f"Generating thumbnail from {stl_path}")
    generator = ThumbnailGenerator(size=settings.thumbnail_size)
    generator.generate(stl_path, output_path)

    job.add_log(f"Thumbnail saved to {output_path}")

    # Update item in database
    if repo.repo_type.value == "write":
        # Update item with relative path to thumbnail
        rel_path = str(output_path.relative_to(Path(repo.local_path)))
        item.thumb_path = rel_path

        # Commit and push thumbnail
        job.add_log("Committing thumbnail to repository...")
        git_engine = GitEngine(Path(repo.local_path))

        token = None
        ssh_key = None
        if repo.auth_type.value == "token" and repo.token_ref:
            token = repo.token_ref
        if repo.auth_type.value == "ssh" and repo.ssh_key_ref:
            ssh_key = repo.ssh_key_ref

        try:
            git_engine.commit_and_push(
                message=f"Add thumbnail: {item_id}",
                paths=[rel_path],
                token=token,
                ssh_key_path=ssh_key
            )
            job.add_log("Thumbnail committed and pushed")
        except GitError as e:
            job.add_log(f"Warning: Failed to commit thumbnail: {e}")
            # Don't fail the job, thumbnail is still generated locally

    db.commit()
    job.add_log("Thumbnail generation complete")


def handle_print_octoprint(job: Job, payload: dict, db: Session):
    """Handle OctoPrint print job"""
    item_id = payload.get("item_id")
    start = payload.get("start", False)

    if not item_id:
        raise ValueError("Missing item_id in payload")

    job.add_log(f"Sending item {item_id} to OctoPrint (start={start})")

    # Get item
    item = db.query(Item).join(Repo).filter(Item.id == item_id).first()
    if not item:
        raise ValueError(f"Item {item_id} not found")

    # Check if gcode exists
    if not item.gcode_path:
        raise ValueError(f"Item {item_id} has no gcode file")

    # Get gcode file path
    gcode_path = Path(item.repo.local_path) / item.gcode_path

    if not gcode_path.exists():
        raise FileNotFoundError(f"Gcode file not found: {gcode_path}")

    # Get OctoPrint connector
    octoprint = printer_settings.get_octoprint()
    if not octoprint:
        raise ValueError("OctoPrint is not configured")

    job.add_log(f"Uploading {gcode_path.name} to OctoPrint")

    try:
        result = octoprint.upload_and_print(
            file_path=gcode_path,
            filename=f"{item.id}_{gcode_path.name}",
            start_print=start
        )

        job.add_log(f"Upload successful: {result}")

        if start:
            job.add_log("Print started on OctoPrint")

    except PrintError as e:
        raise Exception(f"OctoPrint operation failed: {e}")


def handle_bambu_connect(job: Job, payload: dict, db: Session):
    """Handle Bambu Connect launch (just prepare URLs)"""
    item_id = payload.get("item_id")
    file_type = payload.get("file_type", "gcode")

    if not item_id:
        raise ValueError("Missing item_id in payload")

    job.add_log(f"Preparing Bambu Connect launch for item {item_id}")

    # This is mainly a placeholder - the actual launch happens in frontend
    # We just log it here for tracking purposes

    job.add_log(f"Bambu Connect launch prepared for {item_id} ({file_type})")


def register_all_handlers(job_queue):
    """Register all job handlers with the job queue"""
    job_queue.register_handler(JobType.REPO_SYNC, handle_repo_sync)
    job_queue.register_handler(JobType.THUMB_GEN, handle_thumbnail_generation)
    job_queue.register_handler(JobType.PRINT_OCTOPRINT, handle_print_octoprint)
    job_queue.register_handler(JobType.BAMBU_CONNECT, handle_bambu_connect)

    logger.info("All job handlers registered")
