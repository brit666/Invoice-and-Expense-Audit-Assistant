from datetime import date
from decimal import Decimal

POLICY_VERSION = "policy-1"
CAP = Decimal("100000")


def check(inv, today=None):
    today = today or date.today()
    out = []

    def add(rule, severity, evidence):
        out.append({"kind": "policy", "rule": rule, "duplicate_of_claim_id": None, "severity": severity, "evidence": evidence})

    missing = [k for k in ("vendor", "total", "issued_on") if getattr(inv, k) in (None, "")]
    if missing:
        add("missing_critical_field", "high", {"fields": missing})
    if inv.total is not None and inv.total > CAP:
        add("over_cap", "warn", {"total": str(inv.total), "cap": str(CAP)})
    if inv.issued_on and inv.issued_on > today:
        add("future_date", "high", {"issued_on": inv.issued_on.isoformat()})
    if inv.issued_on and inv.issued_on.weekday() in (4, 5):
        add("weekend_date", "info", {"issued_on": inv.issued_on.isoformat(), "weekday": inv.issued_on.strftime("%A")})
    return out
