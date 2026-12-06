import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import Claim, Invoice, Review, User

router = APIRouter()

FORMULA_PREFIXES = ("=", "+", "-", "@")


def safe_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_PREFIXES) else text


@router.get("/exports/approved.csv")
def approved_csv(user: User = Depends(require_role("approver")), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Claim, Invoice, User.name, Review.approved_version)
        .join(Invoice, Invoice.id == Claim.invoice_id)
        .join(User, User.id == Claim.claimant_id)
        .join(Review, and_(Review.claim_id == Claim.id, Review.decision == "approve"))
        .where(Claim.tenant_id == user.tenant_id, Claim.status == "approved")
        .order_by(Claim.created_at)
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["claim_id", "vendor", "invoice_no", "total", "currency", "issued_on", "claimant", "approved_version"])
    for claim, inv, claimant, approved_version in rows:
        writer.writerow([safe_cell(v) for v in (
            claim.id, inv.vendor, inv.invoice_no, inv.total, inv.currency,
            inv.issued_on.isoformat() if inv.issued_on else None, claimant, approved_version)])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="approved.csv"'})
