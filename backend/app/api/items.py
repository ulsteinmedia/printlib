from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from pathlib import Path
import json
from datetime import datetime
import aiofiles

from ..database import get_db
from ..models import Repo, Item, RepoType, JobType, ItemActivity, ActivityType
from ..schemas import ItemResponse, ItemListResponse, ItemCreate, ItemUpdate, ItemActivityResponse, ItemFileResponse
from ..config import settings
from ..job_queue import job_queue
from ..git_engine import GitEngine
from ..indexer import validate_meta_json

router = APIRouter(prefix="/api/items", tags=["items"])


@router.get("", response_model=ItemListResponse)
def list_items(
    repo_id: Optional[int] = None,
    q: Optional[str] = None,
    tag: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db)
):
    """List items with optional filtering"""

    query = db.query(Item).join(Repo)

    # Filter by repo
    if repo_id:
        query = query.filter(Item.repo_id == repo_id)

    # Search by title/description
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                Item.title.ilike(search_term),
                Item.description.ilike(search_term)
            )
        )

    # Filter by tag
    if tag:
        query = query.filter(Item.tags_json.like(f'%"{tag}"%'))

    # Count total
    total = query.count()

    # Paginate
    offset = (page - 1) * page_size
    items = query.offset(offset).limit(page_size).all()

    # Add repo name to response
    items_response = []
    for item in items:
        tags_list = json.loads(item.tags_json) if item.tags_json else []
        items_response.append(ItemResponse(
            id=item.id,
            repo_id=item.repo_id,
            title=item.title,
            description=item.description,
            tags=tags_list,
            notes=getattr(item, 'notes', None),
            stl_path=item.stl_path,
            gcode_path=item.gcode_path,
            thumb_path=item.thumb_path,
            created_at=item.created_at,
            updated_at=item.updated_at,
            repo_name=item.repo.name,
            download_count=getattr(item, 'download_count', 0) or 0,
            print_count=getattr(item, 'print_count', 0) or 0,
            merged_with_item_id=getattr(item, 'merged_with_item_id', None)
        ))

    total_pages = (total + page_size - 1) // page_size

    return ItemListResponse(
        items=items_response,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/{item_id}", response_model=ItemResponse)
def get_item(item_id: str, db: Session = Depends(get_db)):
    """Get an item by ID with aggregated data from merged items"""
    item = db.query(Item).join(Repo).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Log view activity
    activity = ItemActivity(
        item_id=item_id,
        activity_type=ActivityType.VIEW
    )
    db.add(activity)
    db.commit()

    # Prepare response
    tags_list = json.loads(item.tags_json) if item.tags_json else []

    # Find all items that should be aggregated
    # This includes the current item and all items merged to it
    aggregated_item_ids = [item_id]

    # Get all items that are merged into this one
    merged_items = db.query(Item).filter(Item.merged_with_item_id == item_id).all()
    aggregated_item_ids.extend([mi.id for mi in merged_items])

    # Get aggregated files from all merged items (sorted by date, newest first)
    from ..models import ItemFile
    all_files = db.query(ItemFile).filter(
        ItemFile.item_id.in_(aggregated_item_ids)
    ).order_by(ItemFile.uploaded_at.desc()).all()

    # Get aggregated activity log from all merged items (last 50, sorted by date)
    all_activity = db.query(ItemActivity).filter(
        ItemActivity.item_id.in_(aggregated_item_ids)
    ).order_by(ItemActivity.created_at.desc()).limit(50).all()

    # Aggregate download and print counts more efficiently
    aggregated_items = db.query(Item).filter(Item.id.in_(aggregated_item_ids)).all()
    total_downloads = sum((getattr(item, 'download_count', 0) or 0) for item in aggregated_items)
    total_prints = sum((getattr(item, 'print_count', 0) or 0) for item in aggregated_items)

    return ItemResponse(
        id=item.id,
        repo_id=item.repo_id,
        title=item.title,
        description=item.description,
        tags=tags_list,
        notes=getattr(item, 'notes', None),
        stl_path=item.stl_path,
        gcode_path=item.gcode_path,
        thumb_path=item.thumb_path,
        created_at=item.created_at,
        updated_at=item.updated_at,
        repo_name=item.repo.name,
        files=[ItemFileResponse.model_validate(f) for f in all_files],
        activity_log=[ItemActivityResponse.model_validate(a) for a in all_activity],
        download_count=total_downloads,
        print_count=total_prints,
        merged_with_item_id=getattr(item, 'merged_with_item_id', None)
    )


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    repo_id: int = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # JSON array as string
    stl_file: UploadFile = File(...),
    gcode_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """Upload a new item to a WRITE repository"""

    # Get repo
    repo = db.query(Repo).filter(Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    if repo.repo_type != RepoType.WRITE:
        raise HTTPException(status_code=403, detail="Can only upload to WRITE repositories")

    # Parse tags
    tags_list = []
    if tags:
        try:
            tags_list = json.loads(tags)
        except:
            raise HTTPException(status_code=400, detail="Invalid tags format")

    # Generate item ID from title
    item_id = title.lower().replace(" ", "-").replace("_", "-")
    # Remove special characters
    item_id = "".join(c for c in item_id if c.isalnum() or c == "-")

    # Check if item already exists
    existing = db.query(Item).filter(Item.id == item_id, Item.repo_id == repo_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Item with this ID already exists")

    # Create item directory
    repo_path = Path(repo.local_path)
    item_dir = repo_path / "items" / item_id
    item_dir.mkdir(parents=True, exist_ok=True)

    # Save STL file
    stl_path = item_dir / "model.stl"
    async with aiofiles.open(stl_path, "wb") as f:
        content = await stl_file.read()
        await f.write(content)

    # Save gcode file if provided
    gcode_filename = None
    if gcode_file:
        gcode_path = item_dir / "print.gcode"
        async with aiofiles.open(gcode_path, "wb") as f:
            content = await gcode_file.read()
            await f.write(content)
        gcode_filename = "print.gcode"

    # Create meta.json
    now = datetime.utcnow()
    meta_data = {
        "id": item_id,
        "title": title,
        "description": description,
        "tags": tags_list,
        "files": {
            "stl": "model.stl",
        },
        "createdAt": now.isoformat() + "Z",
        "updatedAt": now.isoformat() + "Z",
        "source": {
            "repoId": repo_id,
            "repoUrl": repo.repo_url,
            "commit": None  # Will be filled after commit
        }
    }

    if gcode_filename:
        meta_data["files"]["gcode"] = gcode_filename

    # Validate
    errors = validate_meta_json(meta_data)
    if errors:
        raise HTTPException(status_code=400, detail=f"Invalid metadata: {errors}")

    meta_path = item_dir / "meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=2)

    # Commit and push
    git_engine = GitEngine(repo_path)

    token = None
    ssh_key = None
    auth_type_str = repo.auth_type.value if hasattr(repo.auth_type, 'value') else repo.auth_type
    if auth_type_str == "token" and repo.token_ref:
        token = repo.token_ref
    if auth_type_str == "ssh" and repo.ssh_key_ref:
        ssh_key = repo.ssh_key_ref

    try:
        rel_item_dir = f"items/{item_id}"
        commit_hash = git_engine.commit_and_push(
            message=f"Add item: {item_id}",
            paths=[f"{rel_item_dir}/*"],
            token=token,
            ssh_key_path=ssh_key
        )

        # Update meta.json with commit hash
        meta_data["source"]["commit"] = commit_hash
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta_data, f, indent=2)

    except Exception as e:
        # Rollback: delete item directory
        import shutil
        if item_dir.exists():
            shutil.rmtree(item_dir)
        raise HTTPException(status_code=500, detail=f"Failed to commit: {e}")

    # Trigger re-index
    job_queue.enqueue(JobType.REPO_SYNC, {"repo_id": repo_id})

    # Create item in DB (will be updated by sync job)
    item = Item(
        id=item_id,
        repo_id=repo_id,
        title=title,
        description=description,
        tags_json=json.dumps(tags_list),
        stl_path=f"items/{item_id}/model.stl",
        gcode_path=f"items/{item_id}/print.gcode" if gcode_filename else None,
        meta_path=f"items/{item_id}/meta.json",
        created_at=now,
        updated_at=now
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    # Prepare response
    return ItemResponse(
        id=item.id,
        repo_id=item.repo_id,
        title=item.title,
        description=item.description,
        tags=tags_list,
        notes=getattr(item, 'notes', None),
        stl_path=item.stl_path,
        gcode_path=item.gcode_path,
        thumb_path=item.thumb_path,
        created_at=item.created_at,
        updated_at=item.updated_at,
        repo_name=repo.name,
        download_count=getattr(item, 'download_count', 0) or 0,
        print_count=getattr(item, 'print_count', 0) or 0,
        merged_with_item_id=getattr(item, 'merged_with_item_id', None)
    )


@router.patch("/{item_id}", response_model=ItemResponse)
def update_item(
    item_id: str,
    update_data: ItemUpdate,
    db: Session = Depends(get_db)
):
    """Update item metadata in WRITE repository"""

    item = db.query(Item).join(Repo).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if item.repo.repo_type != RepoType.WRITE:
        raise HTTPException(status_code=403, detail="Can only update items in WRITE repositories")

    # Update meta.json
    repo_path = Path(item.repo.local_path)
    meta_path = repo_path / item.meta_path

    with open(meta_path, "r", encoding="utf-8") as f:
        meta_data = json.load(f)

    # Update fields
    if update_data.title is not None:
        meta_data["title"] = update_data.title
        item.title = update_data.title

    if update_data.description is not None:
        meta_data["description"] = update_data.description
        item.description = update_data.description

    if update_data.tags is not None:
        meta_data["tags"] = update_data.tags
        item.tags_json = json.dumps(update_data.tags)

    # Notes are stored in DB only, not in meta.json
    if update_data.notes is not None:
        if hasattr(item, 'notes'):
            item.notes = update_data.notes

    meta_data["updatedAt"] = datetime.utcnow().isoformat() + "Z"

    # Log edit activity
    activity = ItemActivity(
        item_id=item_id,
        activity_type=ActivityType.EDIT,
        notes="Metadata updated"
    )
    db.add(activity)

    # Write back
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=2)

    # Commit and push
    git_engine = GitEngine(repo_path)

    token = None
    ssh_key = None
    auth_type_str = item.repo.auth_type.value if hasattr(item.repo.auth_type, 'value') else item.repo.auth_type
    if auth_type_str == "token" and item.repo.token_ref:
        token = item.repo.token_ref
    if auth_type_str == "ssh" and item.repo.ssh_key_ref:
        ssh_key = item.repo.ssh_key_ref

    try:
        git_engine.commit_and_push(
            message=f"Update meta: {item_id}",
            paths=[item.meta_path],
            token=token,
            ssh_key_path=ssh_key
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to commit: {e}")

    db.commit()
    db.refresh(item)

    # Prepare response
    tags_list = json.loads(item.tags_json) if item.tags_json else []
    return ItemResponse(
        id=item.id,
        repo_id=item.repo_id,
        title=item.title,
        description=item.description,
        tags=tags_list,
        notes=getattr(item, 'notes', None),
        stl_path=item.stl_path,
        gcode_path=item.gcode_path,
        thumb_path=item.thumb_path,
        created_at=item.created_at,
        updated_at=item.updated_at,
        repo_name=item.repo.name,
        download_count=getattr(item, 'download_count', 0) or 0,
        print_count=getattr(item, 'print_count', 0) or 0,
        merged_with_item_id=getattr(item, 'merged_with_item_id', None)
    )


@router.post("/{item_id}/attach-gcode", status_code=status.HTTP_200_OK)
async def attach_gcode(
    item_id: str,
    gcode_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Attach gcode file to an item in WRITE repository"""

    item = db.query(Item).join(Repo).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if item.repo.repo_type != RepoType.WRITE:
        raise HTTPException(status_code=403, detail="Can only modify items in WRITE repositories")

    # Save gcode file
    repo_path = Path(item.repo.local_path)
    item_dir = repo_path / "items" / item_id
    gcode_path = item_dir / "print.gcode"

    async with aiofiles.open(gcode_path, "wb") as f:
        content = await gcode_file.read()
        await f.write(content)

    # Update meta.json
    meta_path = item_dir / "meta.json"
    with open(meta_path, "r", encoding="utf-8") as f:
        meta_data = json.load(f)

    meta_data["files"]["gcode"] = "print.gcode"
    meta_data["updatedAt"] = datetime.utcnow().isoformat() + "Z"

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=2)

    # Commit and push
    git_engine = GitEngine(repo_path)

    token = None
    ssh_key = None
    auth_type_str = item.repo.auth_type.value if hasattr(item.repo.auth_type, 'value') else item.repo.auth_type
    if auth_type_str == "token" and item.repo.token_ref:
        token = item.repo.token_ref
    if auth_type_str == "ssh" and item.repo.ssh_key_ref:
        ssh_key = item.repo.ssh_key_ref

    try:
        git_engine.commit_and_push(
            message=f"Add gcode: {item_id}",
            paths=[f"items/{item_id}/print.gcode", f"items/{item_id}/meta.json"],
            token=token,
            ssh_key_path=ssh_key
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to commit: {e}")

    # Update item
    item.gcode_path = f"items/{item_id}/print.gcode"
    db.commit()

    return {"message": "Gcode attached successfully"}


@router.get("/{item_id}/download")
async def download_file(
    item_id: str,
    file_type: str = "stl",  # stl|gcode|meta|thumb
    db: Session = Depends(get_db)
):
    """Download a file for an item"""

    item = db.query(Item).join(Repo).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    repo_path = Path(item.repo.local_path)

    if file_type == "stl":
        file_path = repo_path / item.stl_path
        filename = f"{item_id}.stl"
    elif file_type == "gcode":
        if not item.gcode_path:
            raise HTTPException(status_code=404, detail="Gcode file not found")
        file_path = repo_path / item.gcode_path
        filename = f"{item_id}.gcode"
    elif file_type == "meta":
        file_path = repo_path / item.meta_path
        filename = f"{item_id}_meta.json"
    elif file_type == "thumb":
        if item.thumb_path:
            file_path = repo_path / item.thumb_path
        else:
            # Check cache
            cache_path = settings.cache_dir / "thumbs" / str(item.repo_id) / f"{item_id}.png"
            if not cache_path.exists():
                raise HTTPException(status_code=404, detail="Thumbnail not found")
            file_path = cache_path
        filename = f"{item_id}_thumb.png"
    else:
        raise HTTPException(status_code=400, detail="Invalid file type")

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    # Log download activity (only for stl/gcode, not thumbnails)
    if file_type in ["stl", "gcode"]:
        activity = ItemActivity(
            item_id=item_id,
            activity_type=ActivityType.DOWNLOAD,
            file_type=file_type
        )
        db.add(activity)

        # Increment download counter
        item.download_count = (getattr(item, 'download_count', 0) or 0) + 1
        db.commit()

    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream"
    )
