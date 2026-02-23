from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from .models import RepoType, AuthType, SyncStatus, JobType, JobStatus, ActivityType


# Repo schemas
class RepoBase(BaseModel):
    name: str
    repo_url: str
    repo_type: RepoType
    auth_type: AuthType = AuthType.NONE
    default_branch: str = "main"
    sync_mode: str = "manual"
    sync_interval_minutes: int = 10
    lfs_enabled: bool = False


class RepoCreate(RepoBase):
    token: Optional[str] = None  # plain token, will be encrypted
    ssh_key: Optional[str] = None  # plain key, will be encrypted


class RepoUpdate(BaseModel):
    name: Optional[str] = None
    repo_url: Optional[str] = None
    auth_type: Optional[AuthType] = None
    token: Optional[str] = None
    ssh_key: Optional[str] = None
    default_branch: Optional[str] = None
    sync_mode: Optional[str] = None
    sync_interval_minutes: Optional[int] = None
    lfs_enabled: Optional[bool] = None


class RepoResponse(RepoBase):
    id: int
    local_path: str
    last_sync_at: Optional[datetime]
    last_sync_status: SyncStatus
    last_sync_error: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RepoStatus(BaseModel):
    repo_id: int
    current_commit: Optional[str]
    is_dirty: bool
    last_sync_at: Optional[datetime]
    last_sync_status: SyncStatus


# Item schemas
class ItemSource(BaseModel):
    repo_id: int
    repo_url: str
    commit: Optional[str]


class ItemFiles(BaseModel):
    stl: str
    gcode: Optional[str] = None


class ItemMetadata(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    tags: List[str] = []
    files: ItemFiles
    created_at: datetime
    updated_at: datetime
    source: ItemSource


# ItemFile schemas
class ItemFileResponse(BaseModel):
    id: int
    item_id: str
    file_path: str
    file_type: str
    display_name: str
    notes: Optional[str]
    metadata_json: Optional[str]
    uploaded_at: datetime
    repo_id: Optional[int]

    class Config:
        from_attributes = True


class ItemFileCreate(BaseModel):
    file_type: str  # stl, gcode, image, document
    display_name: str
    notes: Optional[str] = None
    metadata_json: Optional[str] = None


class ItemFileUpdate(BaseModel):
    display_name: Optional[str] = None
    notes: Optional[str] = None
    metadata_json: Optional[str] = None


# Activity schemas
class ItemActivityResponse(BaseModel):
    id: int
    item_id: str
    activity_type: ActivityType
    file_type: Optional[str]
    destination: Optional[str]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ItemActivityCreate(BaseModel):
    activity_type: ActivityType
    file_type: Optional[str] = None
    destination: Optional[str] = None
    notes: Optional[str] = None


class ItemResponse(BaseModel):
    id: str
    repo_id: int
    title: str
    description: Optional[str]
    tags: List[str]
    notes: Optional[str]  # internal notes
    stl_path: str
    gcode_path: Optional[str]
    thumb_path: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    repo_name: Optional[str] = None  # populated from join
    files: List[ItemFileResponse] = []  # additional files
    activity_log: List[ItemActivityResponse] = []  # recent activity

    # Statistics
    download_count: int = 0
    print_count: int = 0

    # Merging
    merged_with_item_id: Optional[str] = None

    class Config:
        from_attributes = True


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    tags: List[str] = []
    notes: Optional[str] = None


class ItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


# Job schemas
class JobResponse(BaseModel):
    id: int
    type: JobType
    status: JobStatus
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    log_text: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# Print schemas
class OctoPrintRequest(BaseModel):
    item_id: str
    start: bool = False


class BambuConnectRequest(BaseModel):
    item_id: str
    file_type: str = "gcode"  # stl|gcode


class BambuConnectResponse(BaseModel):
    launch_url: str
    download_url: str


# Item merge schemas
class ItemMergeRequest(BaseModel):
    source_item_id: str  # Item to merge from
    target_item_id: str  # Item to merge into


class ItemUnmergeRequest(BaseModel):
    item_id: str  # Item to unmerge


# Search/filter schemas
class ItemListParams(BaseModel):
    repo_id: Optional[int] = None
    q: Optional[str] = None  # search query
    tag: Optional[str] = None
    page: int = 1
    page_size: int = 50
    include_merged: bool = False  # Include items that are merged into others


class ItemListResponse(BaseModel):
    items: List[ItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
