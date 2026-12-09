"""Notifications: in the app (inbox + live SSE toast) and by email.
Web push was removed in v0.8 - email and the app are the only channels.

Preferences live on the user as a JSON blob:
    {"language": "en", "notifications": {"order_updates": true, ...}}

Buyer switches:   order_updates, promotions, delivery_notifications
Farmer switches:  delivered_orders, weekly_stats, on_demand, ratings
Notifications a user can't sensibly opt out of (a brand-new order on a
farmer's listing) use kind "order" and are always delivered.
"""
import json
from sqlalchemy.orm import Session

from . import models

DEFAULT_NOTIFICATION_PREFS = {
    "order_updates": True, "promotions": True, "delivery_notifications": True,
    "delivered_orders": True, "weekly_stats": True, "on_demand": True, "ratings": True,
    "email": True,          # also send notifications by email (security/account emails always go)
}
# notification kind -> the preference switch that controls it (None = always on)
KIND_TO_PREF = {
    "order": None,
    "order_update": "order_updates",
    "delivery": "delivery_notifications",
    "delivered_order": "delivered_orders",
    "rating": "ratings",
    "return": "order_updates",
}
# Kinds that are always emailed regardless of the "email" switch (account and
# security matters), and kinds that are never emailed (chat - too chatty).
ALWAYS_EMAIL = {"security", "verification", "moderation"}
NEVER_EMAIL = {"message"}


def get_prefs(user: models.User) -> dict:
    try:
        data = json.loads(user.preferences) if user.preferences else {}
    except (TypeError, ValueError):
        data = {}
    notifications = {**DEFAULT_NOTIFICATION_PREFS, **(data.get("notifications") or {})}
    return {"language": data.get("language") or "en", "notifications": notifications}


def save_prefs(user: models.User, language=None, notifications=None) -> dict:
    prefs = get_prefs(user)
    if language in ("en", "zu"):
        prefs["language"] = language
    if notifications:
        for k, v in notifications.items():
            if k in DEFAULT_NOTIFICATION_PREFS:
                prefs["notifications"][k] = bool(v)
    user.preferences = json.dumps(prefs)
    return prefs


def notify(db: Session, user_id: str, kind: str, title: str, body: str = ""):
    """Queue an in-app notification (caller commits), push it live over SSE,
    and email it. Silently skipped if the user switched that category off."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return
    prefs = get_prefs(user)["notifications"]
    pref_key = KIND_TO_PREF.get(kind)
    if pref_key and not prefs.get(pref_key, True):
        return
    db.add(models.Notification(user_id=user_id, kind=kind, title=title, body=body))
    # live delivery (best-effort; never breaks the request)
    try:
        from . import realtime
        realtime.publish(user_id, {"type": "notification", "kind": kind, "title": title, "body": body})
    except Exception:
        pass
    if kind not in NEVER_EMAIL and (kind in ALWAYS_EMAIL or prefs.get("email", True)):
        from . import mailer
        greeting = f"Hi {user.first_name or user.name},\n\n" if (user.first_name or user.name) else ""
        mailer.send_email(user.email, title, f"{greeting}{body}\n\nOpen AgriLink to see the details.")
