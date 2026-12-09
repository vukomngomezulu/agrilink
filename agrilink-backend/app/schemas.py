import re
from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from .catalog import LIVESTOCK_BREEDS, livestock_display_name, is_allowed_name, allowed_names
from . import validators as V

# A strict data-URL: data:<mime>;base64,<base64>. Nothing else is accepted, so
# a value like  data:x" onerror="..."  (an XSS attempt that gets injected into
# an <img src>) is rejected at the API boundary before it can be stored.
_DATA_URL_RE = re.compile(r"^data:(image/(png|jpe?g|gif|webp)|application/pdf);base64,[A-Za-z0-9+/=\s]+$")


def is_safe_data_url(value: str, *, allow_pdf: bool = False) -> bool:
    """True only for a clean base64 image (or PDF) data URL - used to reject an
    XSS payload smuggled into a src field. Shared by the router-level checks."""
    v = (value or "").strip()
    if not _DATA_URL_RE.match(v):
        return False
    if not allow_pdf and v.startswith("data:application/pdf"):
        return False
    return True


def _validate_data_url(value: Optional[str], *, allow_pdf: bool = False) -> Optional[str]:
    if value is None:
        return None
    v = value.strip()
    if not _DATA_URL_RE.match(v):
        raise ValueError("Must be a base64 data URL for a PNG/JPEG/GIF/WEBP image"
                         + (" or a PDF" if allow_pdf else ""))
    if not allow_pdf and v.startswith("data:application/pdf"):
        raise ValueError("Only image uploads are allowed here")
    return v

# Fixed value sets. Declaring them as Literal types means FastAPI rejects any
# other value with a clear 422 error before it can reach the database.
Zone = Literal["Ulundi", "Empangeni", "Richards Bay", "Eshowe", "Nongoma", "Melmoth"]
Role = Literal["farmer", "buyer", "transport", "admin"]
Category = Literal["Vegetables", "Fruits", "Livestock", "Seeds", "Leafy Greens", "Root Vegetables", "Fruit", "Dairy"]
LivestockType = Literal["Pigs", "Chickens", "Cattle", "Horses"]
PayMethod = Literal["card", "eft"]
SavedMethodKind = Literal["card", "eft", "bank"]
ListingCategory = Literal["Vegetables", "Fruits", "Livestock", "Seeds"]
Gender = Literal["Female", "Male"]
VehicleType = Literal["Bakkie", "Truck", "Van", "Motorbike"]
ImageCheck = Literal["match", "unconfirmed", "unavailable", "mismatch"]


class UserCreate(BaseModel):
    """Self-registration (buyer, farmer, transport). Every field is checked by
    app/validators.py; the front-end shows the same rules as inline flags."""
    first_name: str = Field(max_length=60)
    last_name: str = Field(max_length=60)
    email: str = Field(max_length=120)
    username: Optional[str] = Field(default=None, max_length=40)
    phone: str = Field(max_length=25)
    address: str = Field(max_length=220)
    password: str = Field(max_length=128)
    role: Role
    zone: Zone
    # farmers and drivers: basic details the admin reviews (no ID number since v0.9)
    gender: Optional[Gender] = None
    date_of_birth: Optional[date] = None
    # drivers only
    vehicle_reg: Optional[str] = Field(default=None, max_length=20)
    vehicle_type: Optional[VehicleType] = None

    @field_validator("first_name")
    @classmethod
    def _first(cls, v):
        return V.clean_name(v, "First name")

    @field_validator("last_name")
    @classmethod
    def _last(cls, v):
        return V.clean_name(v, "Last name")

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        return V.clean_email(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return V.clean_phone(v)

    @field_validator("address")
    @classmethod
    def _address(cls, v):
        return V.clean_address(v)

    @field_validator("password")
    @classmethod
    def _password(cls, v):
        return V.clean_password(v)

    @field_validator("username")
    @classmethod
    def _username(cls, v):
        return V.clean_username(v) if v not in (None, "") else None

    @model_validator(mode="after")
    def _role_rules(self):
        if self.role in ("farmer", "transport"):
            if not self.gender:
                raise ValueError("Choose your gender")
            if not self.date_of_birth:
                raise ValueError("Date of birth is required")
            V.check_dob(self.date_of_birth)
        else:
            self.gender = self.gender or None
            self.date_of_birth = None      # buyers aren't asked
        if self.role == "transport":
            if not self.vehicle_type:
                raise ValueError("Choose your vehicle type")
            self.vehicle_reg = V.clean_vehicle_reg(self.vehicle_reg or "")
        else:
            self.vehicle_reg = self.vehicle_type = None
        return self


class VerifyEmailIn(BaseModel):
    verify_token: str
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyTokenIn(BaseModel):
    verify_token: str


class ReasonIn(BaseModel):
    reason: str = Field(min_length=10, max_length=500)

    @field_validator("reason")
    @classmethod
    def _strip(cls, v):
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Give a reason of at least 10 characters")
        return v


class ReviewNoteIn(BaseModel):
    note: Optional[str] = Field(default=None, max_length=500)


class UserLogin(BaseModel):
    email: str          # email address OR username
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class VerifyOtpRequest(BaseModel):
    email: str
    otp: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v):
        return V.clean_password(v)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v):
        return V.clean_password(v)


class ProfileUpdate(BaseModel):
    """Profile edits use the same rules as registration. Gender and ID details
    can't be edited here (they are what the admin verified)."""
    first_name: Optional[str] = Field(default=None, max_length=60)
    last_name: Optional[str] = Field(default=None, max_length=60)
    email: Optional[str] = Field(default=None, max_length=120)
    username: Optional[str] = Field(default=None, max_length=40)
    phone: Optional[str] = Field(default=None, max_length=25)
    address: Optional[str] = Field(default=None, max_length=220)
    zone: Optional[Zone] = None
    vehicle_reg: Optional[str] = Field(default=None, max_length=20)
    vehicle_type: Optional[VehicleType] = None

    @field_validator("first_name")
    @classmethod
    def _first(cls, v):
        return None if v is None else V.clean_name(v, "First name")

    @field_validator("last_name")
    @classmethod
    def _last(cls, v):
        return None if v is None else V.clean_name(v, "Last name")

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        return None if v is None else V.clean_email(v)

    @field_validator("username")
    @classmethod
    def _username(cls, v):
        return None if v is None else V.clean_username(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return None if v is None else V.clean_phone(v)

    @field_validator("address")
    @classmethod
    def _address(cls, v):
        return None if v is None else V.clean_address(v)

    @field_validator("vehicle_reg")
    @classmethod
    def _vreg(cls, v):
        return None if v is None else V.clean_vehicle_reg(v)


class PreferencesIn(BaseModel):
    language: Optional[str] = None
    notifications: Optional[dict] = None


class PaymentMethodIn(BaseModel):
    kind: SavedMethodKind = "card"          # card | eft | bank
    label: str = Field(min_length=1, max_length=60)
    last4: Optional[str] = Field(default=None, pattern=r"^\d{4}$")   # exactly 4 digits, never a full number
    is_default: bool = False


class UserOut(BaseModel):
    id: str
    name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: str
    username: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    role: str
    zone: Optional[str] = None
    verified: str
    vehicle_reg: Optional[str] = None
    vehicle_type: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    email_verified: Optional[bool] = None
    verification_note: Optional[str] = None
    email_2fa_enabled: bool = False
    created_at: Optional[datetime] = None

    @field_validator("email_2fa_enabled", mode="before")
    @classmethod
    def _none_false(cls, v):
        return bool(v)

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProductCreate(BaseModel):
    # Produce/seed names come from a fixed list per category (catalog.PRODUCE_NAMES);
    # livestock names are generated from the chosen breed + type.
    name: Optional[str] = Field(default=None, max_length=80)
    category: ListingCategory
    base_price: float = Field(gt=0, le=1_000_000)      # must also be within +/-20% of market (router)
    hours_since_harvest: float = Field(default=0, ge=0, le=24 * 365)
    storage_mult: float = Field(default=1.0, ge=0.1, le=3.0)
    zone: Zone
    quantity: float = Field(default=1.0, gt=0, le=100_000)
    quality_score: Optional[float] = Field(default=None, ge=0, le=100)
    # A photo is required, and the in-browser check must not have flagged it as
    # showing something other than what is being listed.
    image_base64: str = Field(max_length=8_000_000)
    image_check: ImageCheck = "unconfirmed"
    livestock_type: Optional[LivestockType] = None
    breed: Optional[str] = Field(default=None, max_length=60)
    age_months: Optional[float] = Field(default=None, ge=0, le=360)
    weight_kg: Optional[float] = Field(default=None, gt=0, le=5000)

    @field_validator("image_base64")
    @classmethod
    def _check_image(cls, v):
        if not v:
            raise ValueError("A photo of the item is required")
        return _validate_data_url(v, allow_pdf=False)

    @field_validator("image_check")
    @classmethod
    def _no_mismatch(cls, v):
        if v == "mismatch":
            raise ValueError("The photo doesn't look like the item you are listing - upload a photo of the actual item")
        return v

    @model_validator(mode="after")
    def _check_listing_type(self):
        if self.category == "Livestock":
            if not self.livestock_type:
                raise ValueError("Choose a livestock type")
            if self.breed not in LIVESTOCK_BREEDS[self.livestock_type]:
                raise ValueError(f"Choose a breed from the list for {self.livestock_type}")
            self.name = livestock_display_name(self.livestock_type, self.breed)
        else:
            name = (self.name or "").strip()
            if not name:
                raise ValueError("Choose a product name from the list")
            if not is_allowed_name(self.category, name):
                raise ValueError(f"'{name}' isn't a {self.category[:-1].lower() if self.category != 'Seeds' else 'seed'} "
                                 f"product. Choose one of: {', '.join(allowed_names(self.category))}")
            self.name = name
            self.livestock_type = None
            self.breed = None
        return self


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)   # must be in the category's list; ignored for livestock
    base_price: Optional[float] = Field(default=None, gt=0, le=1_000_000)    # re-checked against the +/-20% band
    storage_mult: Optional[float] = Field(default=None, ge=0.1, le=3.0)
    zone: Optional[Zone] = None
    active: Optional[bool] = None
    quantity: Optional[float] = Field(default=None, ge=0, le=100_000)
    breed: Optional[str] = Field(default=None, max_length=60)               # must match the animal's type
    age_months: Optional[float] = Field(default=None, ge=0, le=360)
    weight_kg: Optional[float] = Field(default=None, gt=0, le=5000)


ImageReportReason = Literal["wrong_product", "stock_photo", "quality_misleading", "inappropriate", "other"]


class ImageReportIn(BaseModel):
    """A buyer reporting that a listing's photo is wrong (v0.9.3)."""
    reason: ImageReportReason
    note: Optional[str] = Field(default=None, max_length=300)

    @field_validator("note")
    @classmethod
    def _note(cls, v):
        v = (v or "").strip()
        return v or None

    @model_validator(mode="after")
    def _other_needs_note(self):
        if self.reason == "other" and not (self.note and len(self.note) >= 5):
            raise ValueError("Tell us what is wrong with the photo (at least 5 characters)")
        return self


class PhotoUpdate(BaseModel):
    """A farmer replacing a listing's photo (e.g. after buyers reported it)."""
    image_base64: str = Field(max_length=8_000_000)
    image_check: ImageCheck = "unconfirmed"

    @field_validator("image_base64")
    @classmethod
    def _check_image(cls, v):
        if not v:
            raise ValueError("A photo of the item is required")
        return _validate_data_url(v, allow_pdf=False)

    @field_validator("image_check")
    @classmethod
    def _no_mismatch(cls, v):
        if v == "mismatch":
            raise ValueError("The photo doesn't look like the item you are listing - upload a photo of the actual item")
        return v


class AdminNoteIn(BaseModel):
    note: Optional[str] = Field(default=None, max_length=500)


class ProductOut(BaseModel):
    id: str
    name: str
    category: str
    base_price: float
    zone: str
    farmer_id: str
    farmer_name: Optional[str] = None
    farmer_username: Optional[str] = None
    top_category: Optional[str] = None
    harvested_at: Optional[str] = None
    freshness: float
    price: float
    band: str
    quantity: float = 1.0
    quality_score: Optional[float] = None
    image_base64: Optional[str] = None      # inlined only for single-item / owner views
    image_url: Optional[str] = None         # public list uses this instead of inlining base64
    price_check_label: Optional[str] = None
    price_check_message: Optional[str] = None
    livestock_type: Optional[str] = None
    breed: Optional[str] = None
    age_months: Optional[float] = None
    weight_kg: Optional[float] = None
    active: bool = True
    farmer_rating_avg: Optional[float] = None
    farmer_rating_count: int = 0
    product_rating_avg: Optional[float] = None
    product_rating_count: int = 0
    farmer_verified: bool = False
    image_hidden: bool = False                  # photo hidden after buyer reports (v0.9.3)
    open_image_reports: Optional[int] = None    # only in the farmer's own view

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    order_id: str
    method: PayMethod  # card | eft
    # Only the last four digits and the brand/bank name ever reach the server.
    card_last4: Optional[str] = Field(default=None, pattern=r"^\d{4}$")
    card_brand: Optional[str] = Field(default=None, max_length=30)


class PaymentOut(BaseModel):
    id: str
    order_id: str
    amount: float
    method: str
    status: str
    reference: Optional[str] = None
    card_last4: Optional[str] = None
    card_brand: Optional[str] = None
    created_at: Optional[datetime] = None
    refunded_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class OrderCreate(BaseModel):
    product_id: str = Field(min_length=1, max_length=40)
    quantity: float = Field(default=1.0, gt=0, le=100_000)


class OrderOut(BaseModel):
    id: str
    product_id: str
    buyer_id: str
    farmer_id: str
    transport_id: Optional[str] = None
    price: float
    quantity: float = 1.0
    urgency_at_order: float
    zone: str
    status: str
    rated: bool
    product_name: Optional[str] = None
    buyer_name: Optional[str] = None
    farmer_name: Optional[str] = None
    transport_name: Optional[str] = None
    transport_vehicle: Optional[str] = None
    category: Optional[str] = None
    image_base64: Optional[str] = None
    dropoff_zone: Optional[str] = None
    delivery_address: Optional[str] = None
    distance_km: Optional[float] = None
    return_reason: Optional[str] = None
    return_requested_at: Optional[datetime] = None
    return_reviewed_at: Optional[datetime] = None
    return_review_note: Optional[str] = None
    cancel_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    farmer_reminded_at: Optional[datetime] = None
    farmer_reminders: Optional[int] = None
    driver_reminders: Optional[int] = None
    waiting_on: Optional[str] = None           # payment | farmer | driver - who the countdown is for
    action_deadline: Optional[str] = None      # ISO UTC ("...Z") when the order is auto-cancelled
    seconds_left: Optional[int] = None         # server-computed, immune to a wrong phone clock
    total_seconds: Optional[int] = None
    image_url: Optional[str] = None
    picked_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    payment_status: Optional[str] = None       # unpaid | pending | paid | failed | refunded
    eta_from: Optional[str] = None             # estimated delivery window, ISO UTC ("...Z")
    eta_to: Optional[str] = None
    handoff_code: Optional[str] = None         # buyer reads this to the driver on delivery
    arrived_pickup: Optional[bool] = None
    arrived_dropoff: Optional[bool] = None

    class Config:
        from_attributes = True


class ReturnRequest(BaseModel):
    reason: str = Field(max_length=300)

    @field_validator("reason")
    @classmethod
    def _reason(cls, v):
        v = (v or "").strip()
        if len(v) < 5:
            raise ValueError("Tell us what went wrong (at least 5 characters)")
        return v


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class LocationIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class CodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class TwoFactorLoginIn(BaseModel):
    login_token: str
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class LoginTokenIn(BaseModel):
    login_token: str


class PasswordIn(BaseModel):
    password: str


class HandoffIn(BaseModel):
    code: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class DeleteAccountRequest(BaseModel):
    password: str


class RatingCreate(BaseModel):
    """After delivery the buyer rates the product, the delivery (driver), the
    farmer and the AgriLink app experience. `freshness_value` / `driver_value`
    are the pre-v0.9 names and are still accepted."""
    order_id: str
    product_value: Optional[int] = Field(default=None, ge=1, le=5)
    delivery_value: Optional[int] = Field(default=None, ge=1, le=5)
    farmer_value: int = Field(ge=1, le=5)
    app_value: Optional[int] = Field(default=None, ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=500)          # review of the product / farmer
    app_comment: Optional[str] = Field(default=None, max_length=500)      # feedback about the app
    freshness_value: Optional[int] = Field(default=None, ge=1, le=5)
    driver_value: Optional[int] = Field(default=None, ge=1, le=5)

    @model_validator(mode="after")
    def _names(self):
        self.product_value = self.product_value or self.freshness_value
        self.freshness_value = self.freshness_value or self.product_value
        self.delivery_value = self.delivery_value or self.driver_value
        if not self.product_value:
            raise ValueError("Rate the product (1-5 stars)")
        return self


class MarketPriceOut(BaseModel):
    market_price: float
    min_price: float
    max_price: float
    band_pct: int
    reference_price: float
    zone_cost_index: float
    unit: str
    reference_date: str
    source: str
    source_url: str = ""
    observed: bool = False
    stale: bool = True
    note: str = ""
    advisory_only: bool = False
