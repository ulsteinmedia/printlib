from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pathlib import Path
from typing import List
import json
import shutil

from ..database import get_db
from ..models import Item, ItemFile, Repo
from ..schemas import ItemFileResponse, ItemFileCreate, ItemFileUpdate
from ..config import settings

router = APIRouter(prefix="/api/items", tags=["item-files"])


@router.post("/{item_id}/files", response_model=ItemFileResponse)
async def upload_item_file(
    item_id: str,
    file: UploadFile = File(...),
    file_type: str = "image",  # stl, gcode, image, document
    display_name: str = None,
    notes: str = None,
    metadata_json: str = None,
    db: Session = Depends(get_db)
):
    """Upload an additional file to an item"""

    # Get item
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Use filename as display name if not provided
    if not display_name:
        display_name = file.filename

    # Determine storage location
    # Store user-uploaded files in cache directory
    cache_dir = settings.CACHE_DIR / "uploads" / item_id
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    import time
    timestamp = int(time.time())
    file_ext = Path(file.filename).suffix
    filename = f"{timestamp}_{file.filename}"
    file_path = cache_dir / filename

    # Save file
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create database record
    relative_path = f"cache/uploads/{item_id}/{filename}"
    item_file = ItemFile(
        item_id=item_id,
        file_path=relative_path,
        file_type=file_type,
        display_name=display_name,
        notes=notes,
        metadata_json=metadata_json,
        repo_id=None  # User uploads are not in repo
    )

    db.add(item_file)
    db.commit()
    db.refresh(item_file)

    return item_file


@router.get("/{item_id}/files", response_model=List[ItemFileResponse])
def get_item_files(
    item_id: str,
    db: Session = Depends(get_db)
):
    """Get all files for an item"""

    # Get item
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    return item.files


@router.patch("/{item_id}/files/{file_id}", response_model=ItemFileResponse)
def update_item_file(
    item_id: str,
    file_id: int,
    update: ItemFileUpdate,
    db: Session = Depends(get_db)
):
    """Update file metadata (display name, notes, metadata)"""

    # Get file
    item_file = db.query(ItemFile).filter(
        ItemFile.id == file_id,
        ItemFile.item_id == item_id
    ).first()

    if not item_file:
        raise HTTPException(status_code=404, detail="File not found")

    # Update fields
    if update.display_name is not None:
        item_file.display_name = update.display_name
    if update.notes is not None:
        item_file.notes = update.notes
    if update.metadata_json is not None:
        item_file.metadata_json = update.metadata_json

    db.commit()
    db.refresh(item_file)

    return item_file


@router.delete("/{item_id}/files/{file_id}")
def delete_item_file(
    item_id: str,
    file_id: int,
    db: Session = Depends(get_db)
):
    """Delete a file"""

    # Get file
    item_file = db.query(ItemFile).filter(
        ItemFile.id == file_id,
        ItemFile.item_id == item_id
    ).first()

    if not item_file:
        raise HTTPException(status_code=404, detail="File not found")

    # Delete physical file if it's in cache
    if item_file.file_path.startswith("cache/"):
        file_path = settings.CACHE_DIR / item_file.file_path.replace("cache/", "")
        if file_path.exists():
            file_path.unlink()

    # Delete database record
    db.delete(item_file)
    db.commit()

    return {"message": "File deleted successfully"}


@router.get("/{item_id}/files/{file_id}/download")
def download_item_file(
    item_id: str,
    file_id: int,
    db: Session = Depends(get_db)
):
    """Download a specific file"""
    from fastapi.responses import FileResponse

    # Get file
    item_file = db.query(ItemFile).filter(
        ItemFile.id == file_id,
        ItemFile.item_id == item_id
    ).first()

    if not item_file:
        raise HTTPException(status_code=404, detail="File not found")

    # Determine file path
    if item_file.file_path.startswith("cache/"):
        file_path = settings.CACHE_DIR / item_file.file_path.replace("cache/", "")
    elif item_file.repo_id:
        # File is in a repo
        repo = db.query(Repo).filter(Repo.id == item_file.repo_id).first()
        if repo:
            file_path = Path(repo.local_path) / item_file.file_path
        else:
            raise HTTPException(status_code=404, detail="Repo not found")
    else:
        raise HTTPException(status_code=404, detail="File path not found")

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(
        path=str(file_path),
        filename=item_file.display_name,
        media_type="application/octet-stream"
    )
