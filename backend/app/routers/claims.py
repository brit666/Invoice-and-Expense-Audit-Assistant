import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import log
from ..db import get_db
from ..deps import current_user, require_role
from ..models import AuditEvent, Claim, Finding, Invoice, User
from ..services import dupes, jobs, policy
from .invoices import invoice_out

router = APIRouter()


class ClaimIn(BaseModel):
    invoice_id: uuid.UUID


class ScanIn(BaseModel):
    claim_id: uuid.UUID


def claim_out(c):
    return {"id": str(c.id), "invoice_id": str(c.invoice_id), "claimant_id": str(c.claimant_id), "status": c.status,
            "policy_version": c.policy_version, "version": c.version, "created_at": c.created_at.isoformat()}


def finding_out(f):
    return {"id": str(f.id), "kind": f.kind, "rule": f.rule, "severity": f.severity, "evidence": f.evidence,
            "duplicate_of_claim_id": str(f.duplicate_of_claim_id) if f.duplicate_of_claim_id else None}


def get_claim(db, user, claim_id):
    c = db.get(Claim, claim_id)
    if not c or c.tenant_id != user.tenant_id or (user.role == "employee" and c.claimant_id != user.id):
        raise HTTPException(404, "Claim not found")
    return c


def do_scan(db, claim_id):
    claim = db.get(Claim, uuid.UUID(claim_id))
    inv = db.get(Invoice, claim.invoice_id)
    rows = db.execute(select(Claim.id, Invoice).join(Invoice, Invoice.id == Claim.invoice_id)
                      .where(Claim.tenant_id == claim.tenant_id, Claim.id != claim.id)).all()
    found = dupes.find(inv, [(cid, o) for cid, o in rows]) + policy.check(inv)
    for old in db.scalars(select(Finding).where(Finding.claim_id == claim.id)):
        db.delete(old)
    for f in found:
        db.add(Finding(tenant_id=claim.tenant_id, claim_id=claim.id, **f))
    claim.status, claim.policy_version = "scanned", policy.POLICY_VERSION
    claim.version += 1
    db.add(AuditEvent(
        tenant_id=claim.tenant_id, actor_id=None, action="claim.scan", resource_id=str(claim.id), detail={"findings": len(found)}))
    return claim.id


@router.post("/p03/claims", status_code=201)
def create(body: ClaimIn, user: User = Depends(require_role("employee")), db: Session = Depends(get_db)):
    inv = db.get(Invoice, body.invoice_id)
    if not inv or inv.tenant_id != user.tenant_id or inv.uploader_id != user.id:
        raise HTTPException(404, "Invoice not found")
    if inv.status != "extracted":
        raise HTTPException(422, "Invoice is not extracted")
    if db.scalar(select(Claim.id).where(Claim.invoice_id == inv.id)):
        raise HTTPException(409, "Invoice already claimed")
    claim = Claim(tenant_id=user.tenant_id, invoice_id=inv.id, claimant_id=user.id)
    db.add(claim)
    db.flush()
    log(db, user, "claim.create", claim.id)
    db.commit()
    return claim_out(claim)


@router.get("/p03/claims")
def list_claims(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = (select(Claim, Invoice).join(Invoice, Invoice.id == Claim.invoice_id)
         .where(Claim.tenant_id == user.tenant_id).order_by(Claim.created_at.desc()))
    if user.role == "employee":
        q = q.where(Claim.claimant_id == user.id)
    return [{**claim_out(c), "vendor": i.vendor, "total": None if i.total is None else str(i.total),
             "issued_on": i.issued_on.isoformat() if i.issued_on else None} for c, i in db.execute(q)]


@router.get("/p03/claims/{claim_id}")
def get(claim_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_claim(db, user, claim_id)
    findings = db.scalars(select(Finding).where(Finding.claim_id == c.id).order_by(Finding.created_at)).all()
    return {**claim_out(c), "invoice": invoice_out(db.get(Invoice, c.invoice_id)), "findings": [finding_out(f) for f in findings]}


@router.post("/p03/duplicate-scans", status_code=202)
def scan(body: ScanIn, bg: BackgroundTasks, user: User = Depends(require_role("employee", "reviewer")), db: Session = Depends(get_db)):
    c = get_claim(db, user, body.claim_id)
    if c.status not in ("submitted", "scanned"):
        raise HTTPException(409, "Claim can no longer be scanned")
    job = jobs.create_job(db, "duplicate_scan", c.id, user.tenant_id)
    bg.add_task(jobs.run, job.id, do_scan)
    return {"job_id": str(job.id)}
