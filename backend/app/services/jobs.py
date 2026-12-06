import uuid

from ..db import SessionLocal
from ..models import Job


def create_job(db, type, input_ref, tenant_id):
    job = Job(tenant_id=tenant_id, type=type, input_ref=str(input_ref))
    db.add(job)
    db.commit()
    return job


def run(job_id, fn):
    """Run fn(db, input_ref) -> output_ref in its own session; job always ends succeeded or failed."""
    with SessionLocal() as db:
        job = db.get(Job, uuid.UUID(str(job_id)))
        job.state = "running"
        db.commit()
        try:
            out = fn(db, job.input_ref)
            db.commit()
            job.state, job.output_ref = "succeeded", None if out is None else str(out)
        except Exception as e:
            db.rollback()
            job.state, job.error_code = "failed", type(e).__name__[:50]
        db.commit()
