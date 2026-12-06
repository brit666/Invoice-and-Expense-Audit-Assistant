import hashlib
import os
import sys
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import imagehash
import pytest
from fastapi import HTTPException
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = "sqlite:///./test_acceptance.db"
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("SEED_PASSWORD", "test-password")
os.environ.setdefault("POSTGRES_PASSWORD", "test-password")

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import Claim, Invoice, User  # noqa: E402
from app.services import dupes, workflow  # noqa: E402

SAMPLES = ROOT.parent / "samples"


def as_invoice(name, **fields):
    path = SAMPLES / name
    img = Image.open(path)
    return SimpleNamespace(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           phash=str(imagehash.phash(img)), **fields)


def test_resized_copy_is_linked_as_near_duplicate():
    original = as_invoice("invoice_a_en.png", vendor="Blue Star Stationery", invoice_no="INV-1001",
                          total=Decimal("4500.00"), issued_on=date(2026, 3, 10), raw_text="Blue Star Stationery INV-1001")
    resized = as_invoice("invoice_a_resized.png", vendor="Blue Star Stationery", invoice_no="INV-1001",
                         total=Decimal("4500.00"), issued_on=date(2026, 3, 10), raw_text="Blue Star Stationery INV-1001")
    original_claim = uuid.uuid4()
    findings = dupes.find(resized, [(original_claim, original)])
    assert len(findings) == 1
    assert findings[0]["kind"] == "near_duplicate"
    assert findings[0]["duplicate_of_claim_id"] == original_claim
    assert "phash" in findings[0]["evidence"]["checks"]


def test_recurring_rent_30_days_apart_is_not_flagged():
    jan = as_invoice("rent_2026_01.png", vendor="Dhaka Property Co", invoice_no="RENT-01",
                     total=Decimal("25000.00"), issued_on=date(2026, 1, 5), raw_text="Dhaka Property Co RENT-01")
    feb = as_invoice("rent_2026_02.png", vendor="Dhaka Property Co", invoice_no="RENT-02",
                     total=Decimal("25000.00"), issued_on=date(2026, 2, 4), raw_text="Dhaka Property Co RENT-02")
    assert dupes.find(feb, [(uuid.uuid4(), jan)]) == []


@pytest.fixture
def db():
    Base.metadata.create_all(engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


def test_claimant_cannot_self_approve(db):
    tenant = uuid.uuid4()
    claimant = User(tenant_id=tenant, email="emp@example.com", name="Employee", role="approver",
                    password_hash="x")
    db.add(claimant)
    db.flush()
    invoice = Invoice(tenant_id=tenant, uploader_id=claimant.id, file_path="x.png", preview_path="x.png",
                      sha256="abc", mime="image/png", status="extracted", currency="BDT", fields={})
    db.add(invoice)
    db.flush()
    claim = Claim(tenant_id=tenant, invoice_id=invoice.id, claimant_id=claimant.id,
                  status="forwarded", policy_version="policy-1")
    db.add(claim)
    db.commit()

    user = db.get(User, claimant.id)
    with pytest.raises(HTTPException) as err:
        workflow.decide(db, user, claim.id, claim.version, "approve", None)
    assert err.value.status_code == 403
