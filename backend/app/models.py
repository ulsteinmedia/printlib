from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from .database import Base


class RepoType(str, enum.Enum):
    WRITE = "write"
    READ = "read"


class AuthType(str, enum.Enum):
    NONE = "none"
    TOKEN = "token"
    SSH = "ssh"


class SyncStatus(str, enum.Enum):
    OK = "ok"
    ERROR = "error"
    NEVER = "never"


class JobType(str, enum.Enum):
    REPO_SYNC = "repo_sync"
    THUMB_GEN = "thumb_gen"
    PRINT_OCTOPRINT = "print_octoprint"
    BAMBU_CONNECT = "bambu_connect"


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


class Repo(Base):
    __tablename__ = "repos"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    repo_url = Column(String, nullable=False)
    repo_type = Column(Enum(RepoType), nullable=False)
    auth_type = Column(Enum(AuthType), default=AuthType.NONE)
    token_ref = Column(String, nullable=True)  # encrypted reference
    ssh_key_ref = Column(String, nullable=True)  # encrypted reference
    local_path = Column(String, nullable=False)
    default_branch = Column(String, default="main")
    sync_mode = Column(String, default="manual")  # manual|interval
    sync_interval_minutes = Column(Integer, default=10)
    lfs_enabled = Column(Integer, default=0)  # 0=false, 1=true (SQLite doesn't have boolean)
    last_sync_at = Column(DateTime, nullable=True)
    last_sync_status = Column(Enum(SyncStatus), default=SyncStatus.NEVER)
    last_sync_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    items = relationship("Item", back_populates="repo", cascade="all, delete-orphan")


class Item(Base):
    __tablename__ = "items"

    id = Column(String, primary_key=True, index=True)  # itemId from meta.json
    repo_id = Column(Integer, ForeignKey("repos.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    tags_json = Column(Text)  # JSON array as string
    notes = Column(Text)  # Internal notes (editable in UI)
    stl_path = Column(String, nullable=False)  # relative to repo (primary STL)
    gcode_path = Column(String, nullable=True)  # relative to repo (primary gcode)
    meta_path = Column(String, nullable=False)  # relative to repo
    thumb_path = Column(String, nullable=True)  # relative to repo or cache
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    last_indexed_commit = Column(String, nullable=True)
    hash = Column(String, nullable=True)  # for change detection

    # Statistics
    download_count = Column(Integer, default=0)  # Total downloads
    print_count = Column(Integer, default=0)  # Total prints sent to printers

    # Merging support - link items from different repos
    merged_with_item_id = Column(String, ForeignKey("items.id"), nullable=True)  # If this item is merged with another

    # Relationships
    repo = relationship("Repo", back_populates="items")
    files = relationship("ItemFile", back_populates="item", cascade="all, delete-orphan")
    activity_log = relationship("ItemActivity", back_populates="item", cascade="all, delete-orphan")

    # Merge relationships
    merged_with = relationship("Item", remote_side=[id], foreign_keys=[merged_with_item_id])  # The item this is merged with
    merged_items = relationship("Item", foreign_keys="Item.merged_with_item_id", back_populates="merged_with")  # Items merged to this one


class ItemFile(Base):
    """Additional files attached to an item (beyond primary STL/gcode)"""
    __tablename__ = "item_files"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(String, ForeignKey("items.id"), nullable=False)
    file_path = Column(String, nullable=False)  # relative to repo or cache
    file_type = Column(String, nullable=False)  # stl, gcode, image, document, etc
    display_name = Column(String, nullable=False)  # user-friendly name
    notes = Column(Text)  # file-specific notes
    metadata_json = Column(Text)  # JSON metadata (e.g., print settings)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    repo_id = Column(Integer, ForeignKey("repos.id"), nullable=True)  # which repo it's stored in

    # Relationships
    item = relationship("Item", back_populates="files")


class ActivityType(str, enum.Enum):
    DOWNLOAD = "download"
    PRINT_OCTOPRINT = "print_octoprint"
    PRINT_BAMBU = "print_bambu"
    VIEW = "view"
    EDIT = "edit"


class ItemActivity(Base):
    """Activity log for items (downloads, prints, etc)"""
    __tablename__ = "item_activity"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(String, ForeignKey("items.id"), nullable=False)
    activity_type = Column(Enum(ActivityType), nullable=False)
    file_type = Column(String, nullable=True)  # stl, gcode, etc
    destination = Column(String, nullable=True)  # printer name, download, etc
    notes = Column(Text)  # additional context
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    item = relationship("Item", back_populates="activity_log")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(JobType), nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    payload_json = Column(Text)  # JSON payload as string
    log_text = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    def add_log(self, message: str):
        """Append message to log"""
        timestamp = datetime.utcnow().isoformat()
        log_line = f"[{timestamp}] {message}\n"
        if self.log_text:
            self.log_text += log_line
        else:
            self.log_text = log_line
