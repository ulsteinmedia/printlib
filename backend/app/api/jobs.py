from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from ..models import Job, JobType, JobStatus
from ..schemas import JobResponse

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=List[JobResponse])
def list_jobs(
    job_type: Optional[JobType] = None,
    status: Optional[JobStatus] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List jobs with optional filtering"""

    query = db.query(Job).order_by(Job.created_at.desc())

    if job_type:
        query = query.filter(Job.type == job_type)

    if status:
        query = query.filter(Job.status == status)

    jobs = query.limit(limit).all()

    return jobs


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get a job by ID"""

    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job
