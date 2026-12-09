"""Input rules shared by the request schemas (registration, profile edits,
re-submitted verification details). The front-end mirrors these in
branding/agrilink.js so people see a flag next to the field before they submit,
but the server is the one that enforces them.

South African formats:
  * phone      - 10 digits starting 0 (e.g. 082 555 0101) or +27 followed by 9
                 digits. Stored normalised as "082 555 0101".
  * date of birth - farmers and drivers must be 18-100 years old (v0.9
                 replaced the SA ID number with this; parse_sa_id is kept only
                 for reference and is no longer used by the app).
  * vehicle reg - letters and digits (e.g. "NP 12 AB GP", "ND 123-456").
"""
import re
from datetime import date

NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ' \-]{0,48}[A-Za-zÀ-ÖØ-öø-ÿ]$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._%+\-]{0,62}[A-Za-z0-9_%+\-])?@"
                      r"(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
VEHICLE_REG_RE = re.compile(r"^(?=.*[A-Z])(?=.*\d)[A-Z0-9][A-Z0-9 \-]{2,10}[A-Z0-9]$")

GENDERS = ("Female", "Male")
VEHICLE_TYPES = ("Bakkie", "Truck", "Van", "Motorbike")
MIN_AGE_YEARS = 18


def clean_name(value: str, label: str) -> str:
    v = re.sub(r"\s+", " ", (value or "").strip())
    if not v:
        raise ValueError(f"{label} is required")
    if not NAME_RE.match(v) or "  " in v or "--" in v or "''" in v:
        raise ValueError(f"{label} must be 2-50 letters (spaces, hyphens and apostrophes allowed)")
    return v


def clean_email(value: str) -> str:
    v = (value or "").strip().lower()
    if not v:
        raise ValueError("Email is required")
    if len(v) > 120 or ".." in v or not EMAIL_RE.match(v):
        raise ValueError("Enter a valid email address, e.g. name@example.com")
    return v


def clean_phone(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        raise ValueError("Phone number is required")
    if re.search(r"[^\d+\s()\-]", raw):
        raise ValueError("Phone number may only contain digits, spaces and +")
    digits = re.sub(r"\D", "", raw)
    if raw.startswith("+") or (digits.startswith("27") and len(digits) == 11):
        if not digits.startswith("27"):
            raise ValueError("Only South African numbers (+27) are supported")
        digits = "0" + digits[2:]
    if len(digits) != 10 or not digits.startswith("0") or digits[1] == "0":
        raise ValueError("Enter a 10-digit South African number, e.g. 082 555 0101")
    return f"{digits[:3]} {digits[3:6]} {digits[6:]}"


def clean_password(value: str) -> str:
    v = value or ""
    if len(v) < 8 or len(v) > 128:
        raise ValueError("Password must be 8-128 characters")
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("Password must contain at least one letter and one number")
    return v


def clean_address(value: str) -> str:
    v = re.sub(r"\s+", " ", (value or "").strip())
    if not v:
        raise ValueError("Address is required")
    if len(v) < 5 or len(v) > 200 or len(re.findall(r"[A-Za-z]", v)) < 3:
        raise ValueError("Enter a real address (5-200 characters, e.g. 14 Marine Drive, Richards Bay)")
    if re.search(r"[<>{}]", v):
        raise ValueError("Address contains characters that aren't allowed")
    return v


def clean_username(value: str) -> str:
    v = (value or "").strip()
    if not USERNAME_RE.match(v):
        raise ValueError("Username must be 3-30 characters: letters, numbers, _ or .")
    return v


def clean_vehicle_reg(value: str) -> str:
    v = re.sub(r"\s+", " ", (value or "").strip().upper())
    if not v:
        raise ValueError("Vehicle registration is required")
    if not VEHICLE_REG_RE.match(v):
        raise ValueError("Enter a valid registration, e.g. NP 12 AB GP or ND 123-456")
    return v


# ------------------------------------------------------------- SA ID numbers
def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def parse_sa_id(value: str, today: date | None = None) -> dict:
    """Validate a South African ID number and return what it encodes:
    {"id_number", "date_of_birth", "gender", "citizen"}. Raises ValueError with
    a message a person can act on."""
    v = re.sub(r"\s", "", value or "")
    if not v:
        raise ValueError("ID number is required")
    if not re.fullmatch(r"\d{13}", v):
        raise ValueError("ID number must be exactly 13 digits")
    today = today or date.today()
    yy, mm, dd = int(v[0:2]), int(v[2:4]), int(v[4:6])
    century = 2000 if 2000 + yy <= today.year else 1900
    try:
        dob = date(century + yy, mm, dd)
    except ValueError:
        raise ValueError("ID number doesn't start with a valid date of birth (YYMMDD)")
    if dob > today:
        raise ValueError("ID number has a date of birth in the future")
    if v[10] not in "012":
        raise ValueError("ID number has an invalid citizenship digit")
    if not _luhn_ok(v):
        raise ValueError("ID number is not valid - please check the digits")
    gender = "Female" if int(v[6:10]) < 5000 else "Male"
    return {"id_number": v, "date_of_birth": dob, "gender": gender, "citizen": v[10] == "0"}


def age_on(dob: date, today: date | None = None) -> int:
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def check_identity(id_number: str, gender: str) -> dict:
    """Full registration-time identity check: valid ID, adult, and the declared
    gender matches what the ID number encodes."""
    if gender not in GENDERS:
        raise ValueError("Choose your gender as it appears on your ID (Female or Male)")
    info = parse_sa_id(id_number)
    if age_on(info["date_of_birth"]) < MIN_AGE_YEARS:
        raise ValueError(f"You must be at least {MIN_AGE_YEARS} years old to register")
    if info["gender"] != gender:
        raise ValueError("The gender you selected doesn't match your ID number - check both")
    return info


MAX_AGE_YEARS = 100


def check_dob(dob: date, today: date | None = None) -> date:
    """Farmers and drivers give a date of birth instead of an ID number."""
    if dob is None:
        raise ValueError("Date of birth is required")
    today = today or date.today()
    if dob > today:
        raise ValueError("Date of birth can't be in the future")
    age = age_on(dob, today)
    if age < MIN_AGE_YEARS:
        raise ValueError(f"You must be at least {MIN_AGE_YEARS} years old to register")
    if age > MAX_AGE_YEARS:
        raise ValueError("Check the year of your date of birth")
    return dob


def mask_email(email: str) -> str:
    local, _, domain = (email or "").partition("@")
    if not domain:
        return email
    return (local[:1] + "***" + (local[-1:] if len(local) > 2 else "")) + "@" + domain
