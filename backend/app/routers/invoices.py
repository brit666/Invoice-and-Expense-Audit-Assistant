import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import log
from ..db import get_db
from ..deps import current_user
from ..models import Claim, Invoice, User
from ..services import extract, jobs
from .uploads import get_invoice

router = APIRouter()


class ExtractIn(BaseModel):
    document_id: uuid.UUID


class PatchIn(BaseModel):
    expected_version: int
    vendor: str | None = None
    invoice_no: str | None = None
    total: Decimal | None = None
    issued_on: date | None = None


def invoice_out(i):
    return {"id": str(i.id), "status": i.status, "version": i.version, "vendor": i.vendor, "invoice_no": i.invoice_no,
            "total": None if i.total is None else str(i.total), "currency": i.currency,
            "issued_on": i.issued_on.isoformat() if i.issued_on else None, "fields": i.fields, "mime": i.mime}


def ensure_unclaimed(db, inv):
    if db.scalar(select(Claim.id).where(Claim.invoice_id == inv.id)):
        raise HTTPException(409, "Invoice already claimed")


def do_extract(db, invoice_id):
    inv = db.get(Invoice, uuid.UUID(invoice_id))
    inv.status = "extracting"
    db.commit()
    try:
        extract.extract(inv)
    except Exception:
        inv.status = "failed"
        db.commit()
        raise
    return inv.id


@router.post("/p03/invoice-extractions", status_code=202)
def start(body: ExtractIn, bg: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inv = get_invoice(db, user, body.document_id)
    ensure_unclaimed(db, inv)
    job = jobs.create_job(db, "invoice_extraction", inv.id, user.tenant_id)
    bg.add_task(jobs.run, job.id, do_extract)
    return {"job_id": str(job.id)}


@router.get("/p03/invoices/{invoice_id}")
def get(invoice_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return invoice_out(get_invoice(db, user, invoice_id))


@router.patch("/p03/invoices/{invoice_id}")
def patch(invoice_id: uuid.UUID, body: PatchIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inv = get_invoice(db, user, invoice_id)
    ensure_unclaimed(db, inv)
    if body.expected_version != inv.version:
        raise HTTPException(409, "Stale version")
    fields = dict(inv.fields)
    for k in ("vendor", "invoice_no", "total", "issued_on"):
        v = getattr(body, k)
        if v is not None:
            setattr(inv, k, v)
            old = fields.get(k, {})
            fields[k] = {"value": v.isoformat() if isinstance(v, date) else str(v), "bbox": old.get("bbox"), "conf": 1.0, "source": "manual"}
    inv.fields = fields
    inv.version += 1
    log(db, user, "invoice.edit", inv.id, {"fields": [k for k in fields if fields[k]["source"] == "manual"]})
    db.commit()
    return invoice_out(inv)
