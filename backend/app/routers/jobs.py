import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Job, User

router = APIRouter()


@router.get("/jobs/{job_id}")
def get_job(job_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or job.tenant_id != user.tenant_id:
        raise HTTPException(404, "Job not found")
    return {"state": job.state, "output_ref": job.output_ref, "error_code": job.error_code}
