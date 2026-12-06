import hashlib
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import current_user
from ..models import Invoice, User

router = APIRouter()
MAX = 10 * 1024 * 1024
TYPES = [(b"%PDF-", "application/pdf", "pdf"), (b"\x89PNG\r\n\x1a\n", "image/png", "png"), (b"\xff\xd8\xff", "image/jpeg", "jpg")]


def get_invoice(db, user, invoice_id):
    inv = db.get(Invoice, invoice_id)
    if not inv or inv.tenant_id != user.tenant_id or (user.role == "employee" and inv.uploader_id != user.id):
        raise HTTPException(404, "Document not found")
    return inv


@router.post("/uploads")
async def upload(file: UploadFile, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = await file.read(MAX + 1)
    if len(data) > MAX:
        raise HTTPException(413, "File too large")
    kind = next(((m, e) for sig, m, e in TYPES if data.startswith(sig)), None)
    if not kind:
        raise HTTPException(422, "Only PDF, PNG or JPG files are accepted")
    folder = Path(settings.UPLOAD_DIR) / uuid.uuid4().hex
    folder.mkdir(parents=True)
    path = folder / f"original.{kind[1]}"
    path.write_bytes(data)
    inv = Invoice(tenant_id=user.tenant_id, uploader_id=user.id, file_path=str(path), preview_path=str(folder / "preview.png"),
                  sha256=hashlib.sha256(data).hexdigest(), mime=kind[0])
    db.add(inv)
    db.commit()
    return {"document_id": str(inv.id)}


@router.get("/uploads/{document_id}/preview")
def preview(document_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inv = get_invoice(db, user, document_id)
    if not inv.phash or not Path(inv.preview_path).exists():
        raise HTTPException(404, "Preview not available")
    return FileResponse(inv.preview_path, media_type="image/png")
