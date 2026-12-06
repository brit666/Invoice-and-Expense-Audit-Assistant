import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import User
from ..services import workflow

router = APIRouter()


class DecisionIn(BaseModel):
    resource_id: uuid.UUID
    expected_version: int
    decision: str
    reason: str | None = None


@router.post("/reviews", status_code=201)
def decide(body: DecisionIn, user: User = Depends(require_role("reviewer", "approver")), db: Session = Depends(get_db)):
    return workflow.decide(db, user, body.resource_id, body.expected_version, body.decision, body.reason)
