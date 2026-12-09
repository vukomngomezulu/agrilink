"""Background sweep that enforces the order time limits (v0.9.3).

Every order step that is waiting on someone has a 15-minute countdown:

  * Unpaid order (buyer started checkout, never paid) ....... expires after UNPAID_EXPIRE_MINUTES (15)
  * Paid order waiting for the FARMER to approve ............. cancelled + refunded after FARMER_APPROVE_MINUTES (15),
                                                                 counted from the moment of payment
  * Approved order waiting for a DRIVER to claim it .......... cancelled + refunded after DRIVER_CLAIM_MINUTES (15),
                                                                 counted from the moment the farmer approved

Before a farmer or driver deadline, reminders go out when REMINDER_MINUTES_LEFT
minutes remain (default "10,5": one reminder with 10 minutes left and a final
one with 5 minutes left). Each reminder is an in-app notification, a live (SSE)
push and - if SMTP is configured - an email. The buyer is told when a deadline
passes and the order is cancelled and refunded.

The setting names are new in v0.9.3 (FARMER_APPROVE_MINUTES, DRIVER_CLAIM_MINUTES)
on purpose: older .env files contain DRIVER_CANCEL_MINUTES=30 and
FARMER_REMIND_MINUTES=15, which are now ignored, so upgrading gives the
15-minute rules without editing .env.

All limits come from the environment, so they can be shortened for a demo, e.g.
FARMER_APPROVE_MINUTES=3 DRIVER_CLAIM_MINUTES=3 REMINDER_MINUTES_LEFT=2,1
"""
import os
import threading
import time
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from . import models
from .auth import utcnow
from .lifecycle import cancel_order
from .notify import notify


def _minutes(name: str, default: int) -> int:
    try:
        return max(1, int(os.getenv(name, default)))
    except ValueError:
        return default


def reminder_marks() -> list[int]:
    """Minutes-left marks at which to remind, largest first, e.g. [10, 5]."""
    raw = os.getenv("REMINDER_MINUTES_LEFT", "10,5")
    out = []
    for part in raw.split(","):
        try:
            v = int(part.strip())
        except ValueError:
            continue
        if v > 0:
            out.append(v)
    return sorted(set(out), reverse=True) or [10, 5]


def limits() -> dict:
    return {
        "farmer_cancel": timedelta(minutes=_minutes("FARMER_APPROVE_MINUTES", 15)),
        "cancel": timedelta(minutes=_minutes("DRIVER_CLAIM_MINUTES", 15)),
        "unpaid": timedelta(minutes=_minutes("UNPAID_EXPIRE_MINUTES", 15)),
    }


# ------------------------------------------------------------------ deadlines
def _paid_time(db: Session, o: models.Order):
    if o.paid_at:
        return o.paid_at
    pay = db.query(models.Payment).filter(models.Payment.order_id == o.id, models.Payment.status == "paid") \
        .order_by(models.Payment.created_at.desc()).first()
    return pay.created_at if pay else None


def claim_deadline(order: models.Order) -> datetime:
    """The moment an unclaimed approved order will be cancelled."""
    return (order.accepted_at or order.created_at or utcnow()) + limits()["cancel"]


def approve_deadline(db: Session, order: models.Order):
    """The moment a paid order the farmer hasn't approved will be cancelled (None if unpaid)."""
    paid = _paid_time(db, order)
    return paid + limits()["farmer_cancel"] if paid else None


def payment_deadline(order: models.Order) -> datetime:
    return (order.created_at or utcnow()) + limits()["unpaid"]


def countdown(db: Session, order: models.Order, paid: bool | None = None, now: datetime | None = None) -> dict:
    """What the order is waiting for and how long is left, for the apps' live timers.

    waiting_on: "payment" (buyer) | "farmer" | "driver" | None
    deadline:   naive UTC datetime, or None
    seconds_left: int >= 0 (computed on the server, so a phone with a wrong
                  clock still counts down correctly)."""
    now = now or utcnow()
    who, deadline = None, None
    if order.status == "pending":
        if paid is None:
            paid = _paid_time(db, order) is not None
        if paid:
            who, deadline = "farmer", approve_deadline(db, order)
        else:
            who, deadline = "payment", payment_deadline(order)
    elif order.status == "accepted" and not order.transport_id:
        who, deadline = "driver", claim_deadline(order)
    if not deadline:
        return {"waiting_on": None, "deadline": None, "seconds_left": None, "total_seconds": None}
    total = {"farmer": limits()["farmer_cancel"], "driver": limits()["cancel"], "payment": limits()["unpaid"]}[who]
    return {"waiting_on": who, "deadline": deadline,
            "seconds_left": max(0, int((deadline - now).total_seconds())),
            "total_seconds": int(total.total_seconds())}


def _due_reminders(left: timedelta) -> int:
    """How many reminder marks have been passed with `left` time remaining."""
    mins = left.total_seconds() / 60
    return sum(1 for m in reminder_marks() if mins <= m)


def _left_text(left: timedelta) -> str:
    m = max(1, int(round(left.total_seconds() / 60)))
    return f"{m} minute{'s' if m != 1 else ''}"


# ------------------------------------------------------------------ the sweep
def run_sweep(db: Session, now: datetime | None = None) -> dict:
    now = now or utcnow()
    lim = limits()
    out = {"expired_unpaid": 0, "reminded": 0, "reminded_farmers": 0,
           "cancelled_no_farmer": 0, "cancelled_no_driver": 0}
    paid_ids = {r[0] for r in db.query(models.Payment.order_id).filter(models.Payment.status == "paid")}

    for o in db.query(models.Order).filter(models.Order.status == "pending").all():
        # 1. orders the buyer never paid for
        if o.id not in paid_ids:
            if o.created_at and now - o.created_at >= lim["unpaid"]:
                cancel_order(db, o, "payment_timeout")
                out["expired_unpaid"] += 1
            continue

        # 2. paid, waiting for the farmer: remind at 10 and 5 min left, cancel at 15 min
        deadline = approve_deadline(db, o)
        if not deadline:
            continue
        left = deadline - now
        if left <= timedelta(0):
            cancel_order(db, o, "farmer_timeout")
            out["cancelled_no_farmer"] += 1
            continue
        sent = o.farmer_reminders or (1 if o.farmer_reminded_at else 0)
        due = _due_reminders(left)
        if due > sent:
            o.farmer_reminders = due
            o.farmer_reminded_at = now
            product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
            name = product.name if product else "a product"
            final = due >= len(reminder_marks())
            notify(db, o.farmer_id, "order",
                   ("Final reminder: " if final else "Reminder: ") + f"approve within {_left_text(left)}",
                   f"A paid order for {o.quantity:g} × {name} is waiting for you. "
                   f"Approve or decline it within {_left_text(left)} - after that it is cancelled automatically "
                   "and the buyer is refunded. Open AgriLink → Orders → Approve orders.")
            out["reminded_farmers"] += 1

    # 3. approved orders still waiting for a driver: remind at 10 and 5 min left, cancel at 15 min
    for o in db.query(models.Order).filter(models.Order.status == "accepted", models.Order.transport_id == None).all():  # noqa: E711
        left = claim_deadline(o) - now
        if left <= timedelta(0):
            cancel_order(db, o, "no_driver")
            out["cancelled_no_driver"] += 1
            continue
        sent = o.driver_reminders or (1 if o.driver_reminded_at else 0)
        due = _due_reminders(left)
        if due <= sent:
            continue
        o.driver_reminders = due
        o.driver_reminded_at = now
        product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
        pname = product.name if product else "An order"
        vd = db.query(models.User).filter(models.User.role == "transport", models.User.verified == "verified")
        drivers = vd.filter(models.User.zone == o.zone).all() or vd.all()
        final = due >= len(reminder_marks())
        for d in drivers:
            notify(db, d.id, "delivery",
                   ("Final reminder: " if final else "") + f"Delivery needs a driver - {_left_text(left)} left",
                   f"{pname} in {o.zone} → {o.dropoff_zone or o.zone} hasn't been claimed. "
                   f"Accept it within {_left_text(left)} or it will be cancelled and the buyer refunded.")
        if sent == 0:   # tell the buyer once, not on every reminder
            notify(db, o.buyer_id, "order_update", "Still finding a driver",
                   f"We're still looking for a driver for {product.name if product else 'your order'}. "
                   f"If nobody accepts it in the next {_left_text(left)}, it is cancelled and you are refunded.")
        out["reminded"] += 1
    db.commit()
    return out


def start_background_sweep(session_factory, interval_seconds: int = 20):
    """Run the sweep forever on a daemon thread (set AGRILINK_DISABLE_SCHEDULER=1 to turn off).
    Every 20 s, so a deadline is enforced at most ~20 s late."""
    if os.getenv("AGRILINK_DISABLE_SCHEDULER"):
        return None

    def loop():
        while True:
            db = session_factory()
            try:
                run_sweep(db)
            except Exception as exc:       # never let one bad sweep kill the loop
                print("Order sweep failed:", exc)
                db.rollback()
            finally:
                db.close()
            time.sleep(interval_seconds)

    t = threading.Thread(target=loop, daemon=True, name="agrilink-order-sweep")
    t.start()
    return t
