from .models import AuditEvent


def log(db, actor, action, resource_id, detail=None):
    db.add(AuditEvent(tenant_id=actor.tenant_id, actor_id=actor.id, action=action, resource_id=str(resource_id), detail=detail or {}))
