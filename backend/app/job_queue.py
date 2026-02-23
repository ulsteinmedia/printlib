import logging
from datetime import datetime
from typing import Optional, Callable, Dict
from sqlalchemy.orm import Session
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .models import Job, JobType, JobStatus, Repo
from .database import SessionLocal

logger = logging.getLogger(__name__)


class JobQueue:
    """Simple in-process job queue using APScheduler"""

    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.handlers: Dict[JobType, Callable] = {}

    def register_handler(self, job_type: JobType, handler: Callable):
        """Register a job handler function"""
        self.handlers[job_type] = handler
        logger.info(f"Registered handler for {job_type}")

    def start(self):
        """Start the job queue"""
        self.scheduler.start()
        logger.info("Job queue started")

    def stop(self):
        """Stop the job queue"""
        self.scheduler.shutdown()
        logger.info("Job queue stopped")

    def enqueue(self, job_type: JobType, payload: dict) -> int:
        """
        Enqueue a job for processing

        Args:
            job_type: Type of job
            payload: Job payload data

        Returns:
            Job ID
        """
        db = SessionLocal()
        try:
            import json

            job = Job(
                type=job_type,
                status=JobStatus.QUEUED,
                payload_json=json.dumps(payload)
            )
            db.add(job)
            db.commit()
            db.refresh(job)

            job_id = job.id
            logger.info(f"Enqueued job {job_id}: {job_type}")

            # Schedule immediate execution
            self.scheduler.add_job(
                self._process_job,
                args=[job_id],
                id=f"job_{job_id}",
                replace_existing=True
            )

            return job_id

        finally:
            db.close()

    def schedule_repo_sync(self, repo_id: int, interval_minutes: int):
        """
        Schedule periodic repository sync

        Args:
            repo_id: Repository ID
            interval_minutes: Sync interval in minutes
        """
        job_id = f"repo_sync_{repo_id}"

        # Remove existing job if any
        try:
            self.scheduler.remove_job(job_id)
        except:
            pass

        # Add new scheduled job
        self.scheduler.add_job(
            self._schedule_sync_job,
            trigger=IntervalTrigger(minutes=interval_minutes),
            args=[repo_id],
            id=job_id,
            replace_existing=True
        )

        logger.info(f"Scheduled sync for repo {repo_id} every {interval_minutes} minutes")

    def unschedule_repo_sync(self, repo_id: int):
        """Stop scheduled sync for a repository"""
        job_id = f"repo_sync_{repo_id}"
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"Unscheduled sync for repo {repo_id}")
        except:
            pass

    def _schedule_sync_job(self, repo_id: int):
        """Internal: Create a sync job in the queue"""
        self.enqueue(JobType.REPO_SYNC, {"repo_id": repo_id})

    def _process_job(self, job_id: int):
        """Process a job"""
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if not job:
                logger.error(f"Job {job_id} not found")
                return

            # Update status to running
            job.status = JobStatus.RUNNING
            job.started_at = datetime.utcnow()
            job.add_log(f"Job started: {job.type}")
            db.commit()

            # Get handler
            handler = self.handlers.get(job.type)
            if not handler:
                raise Exception(f"No handler registered for job type: {job.type}")

            # Parse payload
            import json
            payload = json.loads(job.payload_json) if job.payload_json else {}

            # Execute handler
            handler(job, payload, db)

            # Mark as done
            job.status = JobStatus.DONE
            job.finished_at = datetime.utcnow()
            job.add_log("Job completed successfully")
            db.commit()

            logger.info(f"Job {job_id} completed successfully")

        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}")

            # Mark as error
            job.status = JobStatus.ERROR
            job.finished_at = datetime.utcnow()
            job.add_log(f"Job failed: {str(e)}")
            db.commit()

        finally:
            db.close()


# Global job queue instance
job_queue = JobQueue()
