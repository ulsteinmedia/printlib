import pytest
import json
from pathlib import Path

from app.indexer import validate_meta_json, RepoIndexer


def test_validate_meta_json_valid():
    """Test validating a valid meta.json"""
    meta_data = {
        "id": "test-item",
        "title": "Test Item",
        "description": "A test",
        "tags": ["tag1", "tag2"],
        "files": {
            "stl": "model.stl",
            "gcode": "print.gcode"
        }
    }

    errors = validate_meta_json(meta_data)
    assert len(errors) == 0


def test_validate_meta_json_missing_id():
    """Test validation fails with missing id"""
    meta_data = {
        "title": "Test Item",
        "files": {
            "stl": "model.stl"
        }
    }

    errors = validate_meta_json(meta_data)
    assert len(errors) > 0
    assert any("id" in error.lower() for error in errors)


def test_validate_meta_json_missing_title():
    """Test validation fails with missing title"""
    meta_data = {
        "id": "test-item",
        "files": {
            "stl": "model.stl"
        }
    }

    errors = validate_meta_json(meta_data)
    assert len(errors) > 0
    assert any("title" in error.lower() for error in errors)


def test_validate_meta_json_missing_stl():
    """Test validation fails with missing stl file"""
    meta_data = {
        "id": "test-item",
        "title": "Test Item",
        "files": {}
    }

    errors = validate_meta_json(meta_data)
    assert len(errors) > 0
    assert any("stl" in error.lower() for error in errors)


def test_validate_meta_json_invalid_tags():
    """Test validation fails with invalid tags format"""
    meta_data = {
        "id": "test-item",
        "title": "Test Item",
        "files": {
            "stl": "model.stl"
        },
        "tags": "not-a-list"
    }

    errors = validate_meta_json(meta_data)
    assert len(errors) > 0
    assert any("tags" in error.lower() for error in errors)


def test_indexer_with_valid_repo(db_session, sample_repo, temp_dir):
    """Test indexing a repository with valid items"""
    # Create a test repository structure
    repo_path = Path(sample_repo.local_path)
    repo_path.mkdir(parents=True, exist_ok=True)

    # Create .git directory to simulate git repo
    (repo_path / ".git").mkdir(exist_ok=True)

    # Create an item
    item_dir = repo_path / "items" / "test-item"
    item_dir.mkdir(parents=True, exist_ok=True)

    # Create meta.json
    meta_data = {
        "id": "test-item",
        "title": "Test Item",
        "description": "A test item",
        "tags": ["test"],
        "files": {
            "stl": "model.stl"
        },
        "createdAt": "2026-02-11T10:00:00Z",
        "updatedAt": "2026-02-11T10:00:00Z"
    }

    with open(item_dir / "meta.json", "w") as f:
        json.dump(meta_data, f)

    # Create dummy STL file
    (item_dir / "model.stl").touch()

    # Index the repository
    indexer = RepoIndexer(db_session, sample_repo)

    # Mock git status to return a commit hash
    from unittest.mock import patch
    with patch.object(indexer.git_engine, 'status', return_value=("abc123", False)):
        stats = indexer.index_repository()

    # Verify results
    assert stats["indexed"] == 1
    assert stats["updated"] == 0
    assert stats["removed"] == 0
    assert len(stats["errors"]) == 0

    # Verify item was created in database
    items = db_session.query(Item).filter(Item.repo_id == sample_repo.id).all()
    assert len(items) == 1
    assert items[0].id == "test-item"
    assert items[0].title == "Test Item"


def test_indexer_removes_deleted_items(db_session, sample_repo, sample_item, temp_dir):
    """Test that indexer removes items that no longer exist in repo"""
    # Create empty repository structure (no items)
    repo_path = Path(sample_repo.local_path)
    repo_path.mkdir(parents=True, exist_ok=True)
    (repo_path / ".git").mkdir(exist_ok=True)
    (repo_path / "items").mkdir(exist_ok=True)

    # Index the repository
    indexer = RepoIndexer(db_session, sample_repo)

    # Mock git status
    from unittest.mock import patch
    with patch.object(indexer.git_engine, 'status', return_value=("abc123", False)):
        stats = indexer.index_repository()

    # Verify the existing item was removed
    assert stats["removed"] == 1

    # Verify item was deleted from database
    items = db_session.query(Item).filter(Item.repo_id == sample_repo.id).all()
    assert len(items) == 0
