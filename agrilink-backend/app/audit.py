"""Append-only audit trail for administrator actions (SRS 3.3.2)."""
from sqlalchemy.orm import Session

from . import models


def record(db: Session, actor_id: str, action: str, target: str = None, detail: str = None):
    """Queue an audit entry (the caller commits)."""
    db.add(models.AuditLog(actor_id=actor_id, action=action, target=target, detail=detail))
