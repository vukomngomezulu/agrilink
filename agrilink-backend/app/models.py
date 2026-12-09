import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, Boolean, Date, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


def gen_id():
    return str(uuid.uuid4())[:8]


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=True, index=True)
    phone = Column(String, nullable=True)
    address = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False)
    zone = Column(String, nullable=True)
    verified = Column(String, default="pending")
    vehicle_reg = Column(String, nullable=True)
    vehicle_type = Column(String, nullable=True)
    reset_token = Column(String, nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)
    # One-time password (6 digits, stored only as a hash) for the forgot-password flow
    reset_otp = Column(String, nullable=True)
    reset_otp_expires = Column(DateTime, nullable=True)
    reset_otp_attempts = Column(Integer, default=0)
    # Bumped on every password change/reset; embedded in issued tokens so that
    # changing a password invalidates all previously issued tokens.
    session_version = Column(Integer, default=0, nullable=False)
    # v0.9 account status (column `verified`):
    #   unverified - registered, email code not entered yet (can't sign in)
    #   verified   - email confirmed; can use the app
    #   flagged    - an admin flagged the account (reason in verification_note,
    #                emailed to the user): listings hidden, can't list / deliver / order
    # (older rows may still say "pending" or "rejected" from v0.8.)
    gender = Column(String, nullable=True)                 # Female | Male (farmers and drivers)
    date_of_birth = Column(Date, nullable=True)            # farmers and drivers (replaces the SA ID number)
    email_verified = Column(Boolean, nullable=True)        # False until the emailed code is entered; NULL = account from an older build
    email_verified_at = Column(DateTime, nullable=True)
    verification_note = Column(String, nullable=True)      # flag reason
    verified_at = Column(DateTime, nullable=True)
    flagged_at = Column(DateTime, nullable=True)
    # Two-factor authentication by emailed 6-digit code (replaces the v0.7
    # authenticator-app TOTP). One pending code at a time, stored as a hash.
    email_2fa_enabled = Column(Boolean, default=False, nullable=False)
    code_hash = Column(String, nullable=True)
    code_purpose = Column(String, nullable=True)           # login | enable_2fa
    code_expires = Column(DateTime, nullable=True)
    code_attempts = Column(Integer, default=0)
    preferences = Column(Text, nullable=True)   # JSON: language + notification switches
    created_at = Column(DateTime, default=datetime.utcnow)


class Product(Base):
    __tablename__ = "products"
    id = Column(String, primary_key=True, default=gen_id)
    farmer_id = Column(String, ForeignKey("users.id"))
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    base_price = Column(Float, nullable=False)
    harvest_ts = Column(DateTime, default=datetime.utcnow)
    storage_mult = Column(Float, default=1.0)
    demand_factor = Column(Float, default=0.85)
    zone = Column(String, nullable=False)
    active = Column(Boolean, default=True)
    # Set when an administrator unlists a product for moderation. A farmer
    # cannot relist (set active=True) while this is set - only an admin can.
    admin_removed = Column(Boolean, default=False, nullable=False)
    quantity = Column(Float, default=1.0)
    quality_score = Column(Float, nullable=True)
    image_data = Column(Text, nullable=True)       # legacy base64 (kept for back-compat / migration)
    image_path = Column(String, nullable=True)     # file on disk (new storage - see app/images.py)
    image_mime = Column(String, nullable=True)
    thumb_path = Column(String, nullable=True)      # downscaled thumbnail
    # Livestock-specific fields (only set when category == "Livestock")
    livestock_type = Column(String, nullable=True)   # Pigs | Chickens | Cattle | Horses
    breed = Column(String, nullable=True)
    age_months = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)     # per-animal weight for livestock listings
    # Result of the in-browser photo check that the picture matches the listing:
    # match | unconfirmed | unavailable ("mismatch" is refused by the API).
    image_check = Column(String, nullable=True)
    removal_reason = Column(String, nullable=True)   # set when an admin removes the listing
    # v0.9.3 buyer photo reports (see ImageReport). When enough buyers report the
    # photo as wrong it is hidden from the marketplace until the farmer uploads a
    # new one or an admin restores it. The listing itself stays on sale.
    image_hidden = Column(Boolean, default=False, nullable=False)
    image_hidden_at = Column(DateTime, nullable=True)
    image_updated_at = Column(DateTime, nullable=True)

    farmer = relationship("User")


class Payment(Base):
    __tablename__ = "payments"
    id = Column(String, primary_key=True, default=gen_id)
    order_id = Column(String, ForeignKey("orders.id"))
    amount = Column(Float, nullable=False)
    method = Column(String, nullable=False)   # card | eft
    status = Column(String, default="pending")  # pending | paid | failed | refunded
    reference = Column(String, nullable=True)
    card_last4 = Column(String, nullable=True)   # only ever the last four digits
    card_brand = Column(String, nullable=True)   # e.g. Visa | Mastercard | bank name for EFT
    refunded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Order(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True, default=gen_id)
    product_id = Column(String, ForeignKey("products.id"))
    buyer_id = Column(String, ForeignKey("users.id"))
    farmer_id = Column(String, ForeignKey("users.id"))
    transport_id = Column(String, ForeignKey("users.id"), nullable=True)
    price = Column(Float, nullable=False)
    quantity = Column(Float, default=1.0)
    urgency_at_order = Column(Float, nullable=False)
    zone = Column(String, nullable=False)
    # pending -> accepted (farmer approved) -> transit (driver picked up) -> delivered
    # ... or cancelled (before pickup; a paid order is refunded)
    # ... or return_requested -> returned (admin approved + refunded) after delivery
    status = Column(String, default="pending")
    rated = Column(Boolean, default=False)
    dropoff_zone = Column(String, nullable=True)
    delivery_address = Column(String, nullable=True)
    distance_km = Column(Float, nullable=True)
    picked_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    return_reason = Column(Text, nullable=True)
    # Returns are reviewed by an admin before any refund:
    #   delivered -> return_requested -> returned (approved, refunded)
    #                                 -> delivered (rejected, no refund)
    return_requested_at = Column(DateTime, nullable=True)
    return_reviewed_at = Column(DateTime, nullable=True)
    return_reviewed_by = Column(String, ForeignKey("users.id"), nullable=True)
    return_review_note = Column(Text, nullable=True)
    return_rejected = Column(Boolean, default=False)
    accepted_at = Column(DateTime, nullable=True)         # when the farmer approved (driver clock starts)
    driver_reminded_at = Column(DateTime, nullable=True)  # when drivers were reminded about it
    paid_at = Column(DateTime, nullable=True)             # farmer's response window starts after payment
    farmer_reminded_at = Column(DateTime, nullable=True)  # one reminder per paid, unprocessed order
    cancel_reason = Column(String, nullable=True)         # farmer_declined | farmer_timeout | no_driver | payment_timeout | buyer_cancelled
    # v0.9.3: how many countdown reminders have gone out (see scheduler.py).
    farmer_reminders = Column(Integer, default=0)
    driver_reminders = Column(Integer, default=0)
    # Delivery hand-off: buyer reads this 4-digit code to the driver, who must
    # enter it to mark the order delivered (confirms the right recipient).
    handoff_code = Column(String, nullable=True)
    # Live tracking: last known driver position while the order is in transit.
    driver_lat = Column(Float, nullable=True)
    driver_lng = Column(Float, nullable=True)
    driver_loc_at = Column(DateTime, nullable=True)
    arrived_pickup = Column(Boolean, default=False)       # geofence flags
    arrived_dropoff = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ImageReport(Base):
    """A buyer saying a listing's photo doesn't show what is being sold (v0.9.3).
    One open report per buyer per listing. Reviewed by an admin; closed
    automatically when the farmer uploads a replacement photo."""
    __tablename__ = "image_reports"
    id = Column(String, primary_key=True, default=gen_id)
    product_id = Column(String, ForeignKey("products.id"), index=True)
    reporter_id = Column(String, ForeignKey("users.id"), index=True)
    reason = Column(String, nullable=False)   # wrong_product | stock_photo | quality_misleading | inappropriate | other
    note = Column(Text, nullable=True)
    verified_purchase = Column(Boolean, default=False)   # the reporter received this product
    status = Column(String, default="open")   # open | upheld | dismissed | replaced
    reviewed_by = Column(String, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class FreshnessRating(Base):
    __tablename__ = "freshness_ratings"
    id = Column(String, primary_key=True, default=gen_id)
    order_id = Column(String, ForeignKey("orders.id"))
    category = Column(String, nullable=False)
    value = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class TrustRating(Base):
    __tablename__ = "trust_ratings"
    id = Column(String, primary_key=True, default=gen_id)
    subject_id = Column(String, ForeignKey("users.id"))
    order_id = Column(String, ForeignKey("orders.id"))
    value = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Earning(Base):
    __tablename__ = "earnings"
    id = Column(String, primary_key=True, default=gen_id)
    transport_id = Column(String, ForeignKey("users.id"))
    order_id = Column(String, ForeignKey("orders.id"))
    amount = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ProductRating(Base):
    """A buyer's rating of the product itself after delivery (v0.9)."""
    __tablename__ = "product_ratings"
    id = Column(String, primary_key=True, default=gen_id)
    product_id = Column(String, ForeignKey("products.id"), index=True)
    order_id = Column(String, ForeignKey("orders.id"))
    buyer_id = Column(String, ForeignKey("users.id"))
    value = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class AppRating(Base):
    """A buyer's rating of the AgriLink app experience for one order (v0.9)."""
    __tablename__ = "app_ratings"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    order_id = Column(String, ForeignKey("orders.id"))
    value = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ZoneSetting(Base):
    """Admin switch: is a KZN zone currently 'active in marketplace'?
    A zone with no row is active by default."""
    __tablename__ = "zone_settings"
    zone = Column(String, primary_key=True)
    active = Column(Boolean, default=True)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    kind = Column(String, nullable=False)   # order | order_update | delivery | delivered_order | rating ...
    title = Column(String, nullable=False)
    body = Column(Text, nullable=True)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PaymentMethod(Base):
    """A saved way to pay (buyer) or be paid (farmer). Only a label and the
    last four digits are ever stored - never a full card/account number."""
    __tablename__ = "payment_methods"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    kind = Column(String, nullable=False)   # card | eft | bank
    label = Column(String, nullable=False)  # e.g. "Visa", "FNB cheque"
    last4 = Column(String, nullable=True)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Message(Base):
    """Order-scoped chat message between the buyer, farmer and (once assigned)
    the driver on a given order."""
    __tablename__ = "messages"
    id = Column(String, primary_key=True, default=gen_id)
    order_id = Column(String, ForeignKey("orders.id"), index=True)
    sender_id = Column(String, ForeignKey("users.id"), index=True)
    body = Column(Text, nullable=False)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    """Immutable record of every administrator action that changes data
    (SRS 3.3.2). Written by admin_router via app.audit.record()."""
    __tablename__ = "audit_log"
    id = Column(String, primary_key=True, default=gen_id)
    actor_id = Column(String, ForeignKey("users.id"), index=True)
    action = Column(String, nullable=False)       # verify_farmer | remove_listing | retrain_model | set_zone
    target = Column(String, nullable=True)        # id of the thing acted on
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    """Verification documents a farmer uploads (ID, proof of farm, ...) that
    an admin reviews from the verification queue."""
    __tablename__ = "documents"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    name = Column(String, nullable=False)
    # Encrypted at rest (see app.crypto). Column holds ciphertext, not the
    # original data: URL. Decrypted only when an owner/admin reads it.
    data = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
