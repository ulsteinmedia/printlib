import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
import logging

from .models import Repo, Item
from .schemas import ItemMetadata
from .git_engine import GitEngine

logger = logging.getLogger(__name__)


class IndexerError(Exception):
    """Custom exception for indexer operations"""
    pass


class RepoIndexer:
    """Indexes repository items into database"""

    def __init__(self, db: Session, repo: Repo):
        self.db = db
        self.repo = repo
        self.repo_path = Path(repo.local_path)
        self.git_engine = GitEngine(self.repo_path)

    def index_repository(self) -> Dict[str, any]:
        """
        Index all items in the repository
        Returns stats: {indexed: int, updated: int, removed: int, errors: List[str]}
        """
        stats = {
            "indexed": 0,
            "updated": 0,
            "removed": 0,
            "errors": []
        }

        try:
            # Get current commit
            current_commit, _ = self.git_engine.status()

            # Find all meta.json files
            meta_files = list(self.repo_path.rglob("items/*/meta.json"))
            logger.info(f"Found {len(meta_files)} meta.json files in {self.repo.name}")

            # Track all item IDs found in repo
            found_item_ids = set()

            for meta_path in meta_files:
                try:
                    result = self._index_item(meta_path, current_commit)
                    found_item_ids.add(result["item_id"])

                    if result["action"] == "created":
                        stats["indexed"] += 1
                    elif result["action"] == "updated":
                        stats["updated"] += 1

                except Exception as e:
                    error_msg = f"Failed to index {meta_path}: {e}"
                    logger.error(error_msg)
                    stats["errors"].append(error_msg)

            # Find and remove deleted items
            existing_items = self.db.query(Item).filter(Item.repo_id == self.repo.id).all()
            for item in existing_items:
                if item.id not in found_item_ids:
                    logger.info(f"Removing deleted item: {item.id}")
                    self.db.delete(item)
                    stats["removed"] += 1

            self.db.commit()
            logger.info(f"Indexing complete for {self.repo.name}: {stats}")

        except Exception as e:
            logger.error(f"Indexing failed for {self.repo.name}: {e}")
            self.db.rollback()
            raise IndexerError(f"Failed to index repository: {e}")

        return stats

    def _index_item(self, meta_path: Path, current_commit: str) -> Dict[str, any]:
        """
        Index a single item from meta.json
        Returns {item_id: str, action: "created"|"updated"|"skipped"}
        """
        # Read and parse meta.json
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta_data = json.load(f)
        except json.JSONDecodeError as e:
            raise IndexerError(f"Invalid JSON in {meta_path}: {e}")

        # Validate required fields
        if "id" not in meta_data:
            raise IndexerError(f"Missing 'id' field in {meta_path}")
        if "title" not in meta_data:
            raise IndexerError(f"Missing 'title' field in {meta_path}")
        if "files" not in meta_data or "stl" not in meta_data["files"]:
            raise IndexerError(f"Missing 'files.stl' field in {meta_path}")

        item_id = meta_data["id"]
        item_dir = meta_path.parent

        # Check if STL file exists
        stl_filename = meta_data["files"]["stl"]
        stl_path = item_dir / stl_filename
        if not stl_path.exists():
            raise IndexerError(f"STL file not found: {stl_path}")

        # Get relative paths
        stl_rel_path = str(stl_path.relative_to(self.repo_path))
        meta_rel_path = str(meta_path.relative_to(self.repo_path))

        gcode_rel_path = None
        if "gcode" in meta_data["files"] and meta_data["files"]["gcode"]:
            gcode_filename = meta_data["files"]["gcode"]
            gcode_path = item_dir / gcode_filename
            if gcode_path.exists():
                gcode_rel_path = str(gcode_path.relative_to(self.repo_path))

        # Check for thumbnail
        thumb_rel_path = None
        thumb_path = item_dir / "thumb.png"
        if thumb_path.exists():
            thumb_rel_path = str(thumb_path.relative_to(self.repo_path))

        # Calculate hash for change detection
        content_hash = self._calculate_hash(meta_data)

        # Parse dates
        created_at = None
        updated_at = None
        if "createdAt" in meta_data:
            try:
                created_at = datetime.fromisoformat(meta_data["createdAt"].replace("Z", "+00:00"))
            except:
                pass
        if "updatedAt" in meta_data:
            try:
                updated_at = datetime.fromisoformat(meta_data["updatedAt"].replace("Z", "+00:00"))
            except:
                pass

        # Parse tags
        tags = meta_data.get("tags", [])
        tags_json = json.dumps(tags)

        # Check if item already exists
        existing_item = self.db.query(Item).filter(
            Item.id == item_id,
            Item.repo_id == self.repo.id
        ).first()

        action = "skipped"

        if existing_item:
            # Check if item needs update
            if existing_item.hash != content_hash or existing_item.last_indexed_commit != current_commit:
                # Update existing item
                existing_item.title = meta_data["title"]
                existing_item.description = meta_data.get("description")
                existing_item.tags_json = tags_json
                existing_item.stl_path = stl_rel_path
                existing_item.gcode_path = gcode_rel_path
                existing_item.meta_path = meta_rel_path
                existing_item.thumb_path = thumb_rel_path
                existing_item.created_at = created_at
                existing_item.updated_at = updated_at
                existing_item.last_indexed_commit = current_commit
                existing_item.hash = content_hash
                action = "updated"
                logger.debug(f"Updated item: {item_id}")
        else:
            # Create new item
            new_item = Item(
                id=item_id,
                repo_id=self.repo.id,
                title=meta_data["title"],
                description=meta_data.get("description"),
                tags_json=tags_json,
                stl_path=stl_rel_path,
                gcode_path=gcode_rel_path,
                meta_path=meta_rel_path,
                thumb_path=thumb_rel_path,
                created_at=created_at,
                updated_at=updated_at,
                last_indexed_commit=current_commit,
                hash=content_hash
            )
            self.db.add(new_item)
            action = "created"
            logger.debug(f"Created item: {item_id}")

        return {
            "item_id": item_id,
            "action": action
        }

    def _calculate_hash(self, meta_data: dict) -> str:
        """Calculate hash of meta.json content for change detection"""
        # Create a stable string representation
        content_str = json.dumps(meta_data, sort_keys=True)
        return hashlib.sha256(content_str.encode()).hexdigest()


def validate_meta_json(meta_data: dict) -> List[str]:
    """
    Validate meta.json schema
    Returns list of validation errors (empty if valid)
    """
    errors = []

    if "id" not in meta_data:
        errors.append("Missing required field: id")
    elif not isinstance(meta_data["id"], str) or not meta_data["id"]:
        errors.append("Field 'id' must be a non-empty string")

    if "title" not in meta_data:
        errors.append("Missing required field: title")
    elif not isinstance(meta_data["title"], str) or not meta_data["title"]:
        errors.append("Field 'title' must be a non-empty string")

    if "files" not in meta_data:
        errors.append("Missing required field: files")
    else:
        if not isinstance(meta_data["files"], dict):
            errors.append("Field 'files' must be an object")
        elif "stl" not in meta_data["files"]:
            errors.append("Missing required field: files.stl")
        elif not isinstance(meta_data["files"]["stl"], str) or not meta_data["files"]["stl"]:
            errors.append("Field 'files.stl' must be a non-empty string")

    # Optional fields validation
    if "description" in meta_data and not isinstance(meta_data["description"], str):
        errors.append("Field 'description' must be a string")

    if "tags" in meta_data:
        if not isinstance(meta_data["tags"], list):
            errors.append("Field 'tags' must be an array")
        elif not all(isinstance(tag, str) for tag in meta_data["tags"]):
            errors.append("All tags must be strings")

    return errors
