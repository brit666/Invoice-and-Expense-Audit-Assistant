import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import gemini, ocr

BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
CRITICAL = ("vendor", "total", "issued_on")
AMOUNT = re.compile(r"\d[\d,]*(?:\.\d{1,2})?")
NO_RE = re.compile(r"(?:invoice|inv|bill|receipt)\s*(?:no\.?|number|#|নং)?\s*[:#.\-]?\s*([A-Za-z0-9][A-Za-z0-9\-/]{2,})", re.I)
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
DATE_RES = [
    (re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b"), lambda a, b, c: (a, b, c)),
    (re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b"), lambda a, b, c: (c, b, a)),
    (re.compile(r"\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?,?\s+(\d{4})\b"), lambda a, b, c: (c, MONTHS.get(b.lower()[:3], 0), a)),
]


def _box(ws):
    return [min(w["b"][0] for w in ws), min(w["b"][1] for w in ws), max(w["b"][2] for w in ws), max(w["b"][3] for w in ws)]


def _parse_date(text):
    for rx, order in DATE_RES:
        for m in rx.finditer(text):
            try:
                y, mo, d = (int(x) for x in order(*m.groups()))
                return date(y, mo, d), m.group(0)
            except ValueError:
                continue
    return None, None


def _find(lines):
    found = {}
    for ws in lines:
        text = " ".join(w["t"] for w in ws).translate(BN)
        if "vendor" not in found:
            found["vendor"] = (" ".join(w["t"] for w in ws), ws)
        if "invoice_no" not in found and (m := NO_RE.search(text)) and any(c.isdigit() for c in m.group(1)):
            found["invoice_no"] = (m.group(1), ws)
        if "issued_on" not in found:
            d, _ = _parse_date(text)
            if d:
                found["issued_on"] = (d, ws)
        low = text.lower()
        if "sub" not in low and re.search(r"total|মোট", low) and (nums := AMOUNT.findall(text)):
            rank = 2 if "grand" in low else 1
            if rank > found.get("_rank", 0):
                try:
                    found["total"] = (Decimal(nums[-1].replace(",", "")), ws)
                    found["_rank"] = rank
                except InvalidOperation:
                    pass
    found.pop("_rank", None)
    return found


def extract(invoice):
    words, source, phash = ocr.read(invoice.file_path, invoice.mime, invoice.preview_path)
    ls = ocr.lines(words)
    raw = "\n".join(" ".join(w["t"] for w in ws) for ws in ls).translate(BN)
    found = _find(ls)
    fields = {}
    for k, (v, ws) in found.items():
        fields[k] = {"value": v, "bbox": _box(ws), "conf": 0.8, "source": source}
    if any(k not in fields for k in CRITICAL):
        for k, v in gemini.fill(raw, [k for k in CRITICAL + ("invoice_no",) if k not in fields]).items():
            fields[k] = {"value": v, "bbox": None, "conf": 0.5, "source": "llm"}
    invoice.raw_text, invoice.phash = raw, phash
    invoice.fields = {k: {**f, "value": f["value"].isoformat() if isinstance(f["value"], date) else str(f["value"])} for k, f in fields.items()}
    for k in ("vendor", "invoice_no", "total", "issued_on"):
        setattr(invoice, k, fields[k]["value"] if k in fields else None)
    invoice.status = "extracted"
