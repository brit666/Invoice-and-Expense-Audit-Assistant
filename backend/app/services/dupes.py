import imagehash
from rapidfuzz import fuzz


def find(inv, others):
    """others: [(claim_id, invoice)]. Returns finding dicts (kind, rule, duplicate_of_claim_id, severity, evidence)."""
    out = []
    for claim_id, o in others:
        if inv.sha256 == o.sha256:
            out.append({"kind": "exact_duplicate", "rule": "same_sha256", "duplicate_of_claim_id": claim_id, "severity": "high",
                        "evidence": {"other_claim_id": str(claim_id), "checks": ["sha256"]}})
            continue
        if not (inv.vendor and o.vendor and inv.total is not None and o.total is not None):
            continue
        vendor = fuzz.ratio(inv.vendor.lower(), o.vendor.lower())
        if vendor < 90 or inv.total != o.total:
            continue
        days = abs((inv.issued_on - o.issued_on).days) if inv.issued_on and o.issued_on else None
        if days is not None and days > 7:
            continue
        checks, scores = [], {"vendor_ratio": vendor}
        if inv.invoice_no and inv.invoice_no == o.invoice_no:
            checks.append("invoice_no")
        if inv.phash and o.phash:
            dist = imagehash.hex_to_hash(inv.phash) - imagehash.hex_to_hash(o.phash)
            scores["phash_distance"] = int(dist)
            if dist <= 8:
                checks.append("phash")
        if days is not None and days <= 3 and inv.raw_text and o.raw_text:
            text = fuzz.token_set_ratio(inv.raw_text, o.raw_text)
            scores["text_ratio"] = text
            if text >= 85:
                checks.append("date_and_text")
        if checks:
            out.append({"kind": "near_duplicate", "rule": "near_duplicate", "duplicate_of_claim_id": claim_id, "severity": "high",
                        "evidence": {"other_claim_id": str(claim_id), "checks": checks, "scores": scores}})
    return out
