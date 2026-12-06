import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import log
from ..models import Claim, Review, User

# role -> decision -> (required claim status, resulting claim status)
RULES = {
    "reviewer": {"forward": ("scanned", "forwarded"), "reject": ("scanned", "rejected")},
    "approver": {"approve": ("forwarded", "approved"), "reject": ("forwarded", "rejected")},
}


def decide(db: Session, user: User, claim_id: uuid.UUID, expected_version: int, decision: str, reason: str | None):
    claim = db.get(Claim, claim_id)
    if not claim or claim.tenant_id != user.tenant_id:
        raise HTTPException(404, "Claim not found")
    allowed = RULES.get(user.role)
    if allowed is None or decision not in allowed:
        raise HTTPException(403, "Forbidden")
    if claim.claimant_id == user.id:
        raise HTTPException(403, "Cannot decide on your own claim")
    if claim.version != expected_version:
        raise HTTPException(409, "Stale version")
    required, next_status = allowed[decision]
    if claim.status != required:
        raise HTTPException(409, f"Claim must be {required} for this decision")

    claim.status = next_status
    claim.version += 1
    approved_version = claim.version if decision == "approve" else None
    review = Review(tenant_id=user.tenant_id, claim_id=claim.id, reviewer_id=user.id, decision=decision,
                    reason=reason, approved_version=approved_version)
    db.add(review)
    db.flush()
    log(db, user, f"claim.{decision}", claim.id, {"decision_id": str(review.id), "version": claim.version})
    db.commit()
    return {"decision_id": str(review.id), "approved_version": approved_version}
