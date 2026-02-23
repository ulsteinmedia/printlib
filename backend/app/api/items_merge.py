from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Item
from ..schemas import ItemMergeRequest, ItemUnmergeRequest, ItemResponse
import json

router = APIRouter(prefix="/api/items", tags=["item-merge"])


@router.post("/merge")
def merge_items(
    request: ItemMergeRequest,
    db: Session = Depends(get_db)
):
    """Merge two items together (link source to target)"""

    # Get both items
    source_item = db.query(Item).filter(Item.id == request.source_item_id).first()
    target_item = db.query(Item).filter(Item.id == request.target_item_id).first()

    if not source_item:
        raise HTTPException(status_code=404, detail=f"Source item {request.source_item_id} not found")
    if not target_item:
        raise HTTPException(status_code=404, detail=f"Target item {request.target_item_id} not found")

    # Cannot merge an item with itself
    if source_item.id == target_item.id:
        raise HTTPException(status_code=400, detail="Cannot merge an item with itself")

    # Cannot merge if source is already merged
    if getattr(source_item, 'merged_with_item_id', None):
        raise HTTPException(status_code=400, detail=f"Source item is already merged with {source_item.merged_with_item_id}")

    # Cannot merge if target is merged with another item
    if getattr(target_item, 'merged_with_item_id', None):
        raise HTTPException(status_code=400, detail=f"Target item is already merged with {target_item.merged_with_item_id}")

    # Link source to target
    if hasattr(source_item, 'merged_with_item_id'):
        source_item.merged_with_item_id = target_item.id
    db.commit()

    return {
        "message": f"Item {source_item.id} merged into {target_item.id}",
        "source_item_id": source_item.id,
        "target_item_id": target_item.id
    }


@router.post("/unmerge")
def unmerge_item(
    request: ItemUnmergeRequest,
    db: Session = Depends(get_db)
):
    """Unmerge an item (remove link)"""

    item = db.query(Item).filter(Item.id == request.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if not getattr(item, 'merged_with_item_id', None):
        raise HTTPException(status_code=400, detail="Item is not merged")

    # Unlink
    merged_with = item.merged_with_item_id
    if hasattr(item, 'merged_with_item_id'):
        item.merged_with_item_id = None
    db.commit()

    return {
        "message": f"Item {item.id} unmerged from {merged_with}",
        "item_id": item.id
    }


@router.get("/{item_id}/merged", response_model=ItemResponse)
def get_merged_item(
    item_id: str,
    db: Session = Depends(get_db)
):
    """Get the effective merged item (follows merge chain to target)"""

    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Follow merge chain
    current = item
    visited = set()
    while getattr(current, 'merged_with_item_id', None):
        if current.id in visited:
            raise HTTPException(status_code=500, detail="Circular merge detected")
        visited.add(current.id)

        merged_item = db.query(Item).filter(Item.id == current.merged_with_item_id).first()
        if not merged_item:
            # Broken link
            break
        current = merged_item

    # Return the target item
    from ..schemas import ItemFileResponse, ItemActivityResponse

    tags_list = json.loads(current.tags_json) if current.tags_json else []

    # Get activity log
    from ..models import ItemActivity
    activity_log = db.query(ItemActivity).filter(
        ItemActivity.item_id == current.id
    ).order_by(ItemActivity.created_at.desc()).limit(20).all()

    return ItemResponse(
        id=current.id,
        repo_id=current.repo_id,
        title=current.title,
        description=current.description,
        tags=tags_list,
        notes=getattr(current, 'notes', None),
        stl_path=current.stl_path,
        gcode_path=current.gcode_path,
        thumb_path=current.thumb_path,
        created_at=current.created_at,
        updated_at=current.updated_at,
        repo_name=current.repo.name,
        files=[ItemFileResponse.model_validate(f) for f in current.files],
        activity_log=[ItemActivityResponse.model_validate(a) for a in activity_log],
        download_count=getattr(current, 'download_count', 0) or 0,
        print_count=getattr(current, 'print_count', 0) or 0,
        merged_with_item_id=getattr(current, 'merged_with_item_id', None)
    )
