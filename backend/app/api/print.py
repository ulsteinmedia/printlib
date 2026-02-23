from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pathlib import Path

from ..database import get_db
from ..models import Item, Repo, JobType, ItemActivity, ActivityType
from ..schemas import OctoPrintRequest, BambuConnectRequest, BambuConnectResponse
from ..job_queue import job_queue
from ..print_connectors import printer_settings
from ..config import settings

router = APIRouter(prefix="/api/print", tags=["print"])


@router.post("/octoprint")
def print_octoprint(
    request: OctoPrintRequest,
    db: Session = Depends(get_db)
):
    """Send item to OctoPrint"""

    # Check if OctoPrint is configured
    if not printer_settings.is_octoprint_configured():
        raise HTTPException(status_code=400, detail="OctoPrint is not configured")

    # Get item
    item = db.query(Item).join(Repo).filter(Item.id == request.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Check if gcode exists
    if not item.gcode_path:
        raise HTTPException(status_code=400, detail="Item has no gcode file")

    # Log print activity
    activity = ItemActivity(
        item_id=request.item_id,
        activity_type=ActivityType.PRINT_OCTOPRINT,
        file_type="gcode",
        destination="OctoPrint"
    )
    db.add(activity)

    # Increment print counter
    item.print_count = (getattr(item, 'print_count', 0) or 0) + 1
    db.commit()

    # Enqueue job
    job_id = job_queue.enqueue(
        JobType.PRINT_OCTOPRINT,
        {
            "item_id": request.item_id,
            "start": request.start
        }
    )

    return {
        "message": "Print job enqueued",
        "job_id": job_id,
        "item_id": request.item_id,
        "start": request.start
    }


@router.post("/bambu-connect", response_model=BambuConnectResponse)
def print_bambu_connect(
    request: BambuConnectRequest,
    db: Session = Depends(get_db)
):
    """Generate Bambu Connect launch URL"""

    # Check if Bambu Connect is configured
    if not printer_settings.is_bambu_connect_configured():
        raise HTTPException(status_code=400, detail="Bambu Connect is not configured")

    # Get item
    item = db.query(Item).join(Repo).filter(Item.id == request.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Check file type availability
    if request.file_type == "gcode" and not item.gcode_path:
        raise HTTPException(status_code=400, detail="Item has no gcode file")

    # Generate download URL (this assumes the API is accessible from user's machine)
    # In production, you might need to use the actual base URL of the API
    base_url = "http://localhost:8000"  # This should be configurable
    download_url = f"{base_url}/api/items/{item.id}/download?file_type={request.file_type}"

    # Generate launch URL
    launcher = printer_settings.get_bambu_connect()
    launch_url = launcher.generate_launch_url(download_url)

    # Log print activity
    activity = ItemActivity(
        item_id=request.item_id,
        activity_type=ActivityType.PRINT_BAMBU,
        file_type=request.file_type,
        destination="Bambu Connect"
    )
    db.add(activity)

    # Increment print counter
    item.print_count = (getattr(item, 'print_count', 0) or 0) + 1
    db.commit()

    # Optionally log this as a job
    job_queue.enqueue(
        JobType.BAMBU_CONNECT,
        {
            "item_id": request.item_id,
            "file_type": request.file_type
        }
    )

    return BambuConnectResponse(
        launch_url=launch_url,
        download_url=download_url
    )


@router.post("/settings/octoprint")
def configure_octoprint(config: dict):
    """Configure OctoPrint settings"""

    base_url = config.get("base_url")
    api_key = config.get("api_key")
    default_destination = config.get("default_destination", "local")

    if not base_url or not api_key:
        raise HTTPException(status_code=400, detail="base_url and api_key are required")

    # Test connection
    from ..print_connectors import OctoPrintConnector
    connector = OctoPrintConnector(base_url, api_key, default_destination)

    if not connector.test_connection():
        raise HTTPException(status_code=400, detail="Failed to connect to OctoPrint")

    connector.close()

    # Save settings
    printer_settings.set_octoprint(base_url, api_key, default_destination)

    return {"message": "OctoPrint configured successfully"}


@router.post("/settings/bambu-connect")
def configure_bambu_connect(config: dict):
    """Configure Bambu Connect settings"""

    url_template = config.get("url_template", "bambuconnect://import?file={file_url}")

    printer_settings.set_bambu_connect(url_template)

    return {"message": "Bambu Connect configured successfully"}


@router.get("/settings")
def get_printer_settings():
    """Get printer settings (without sensitive data)"""

    return {
        "octoprint": {
            "configured": printer_settings.is_octoprint_configured()
        },
        "bambu_connect": {
            "configured": printer_settings.is_bambu_connect_configured()
        }
    }
