# AgriLink v0.8.0 — validation, ID verification, email, reviewed returns

Built on v0.7.1. Backend suite: **164 passed** (the 123 existing tests, adapted to
the new rules, plus 41 new ones in `tests/test_v08_features.py`). The full flow
below was also walked in a real browser against a running server (45 checks,
no JavaScript errors).

## Buyer
| # | Change | Where |
|---|---|---|
| B1 | **Registration and profile edits are validated** for every role: names (2–50 letters), email format, a 10-digit South African phone number (normalised to `082 555 0101`), a password with a letter and a number, a real address, zone required. Each bad field is flagged in red under the field before submitting; the server enforces the same rules. | `app/validators.py`, `schemas.py`, `branding/agrilink.js` |
| B2 | Payments are labelled **SANDBOX – SIMULATED PAYMENTS** at checkout, on the receipt, in payment history and on farmer payouts. | buyer + farmer apps |
| B3 | **No CVV is asked for anywhere.** Saved payment methods (Settings) store only a card brand + last 4 digits, with a sandbox note. | `buyer-app/app.js` |
| B4 | **Email.** 2FA now emails a 6-digit sign-in code (replaces the authenticator-app QR). Notifications go **in the app and by email only** — web push was removed. Password-reset codes are emailed. Users can turn off notification emails; security/account emails always go. Without SMTP settings, emails are printed in the terminal and saved to `agrilink-backend/outbox/`. | `app/mailer.py`, `app/codes.py`, `notify.py`, `auth_router.py` |

## Farmer
| # | Change | Where |
|---|---|---|
| F1 | Same validated registration (see B1). | |
| F2 | **Product names come from a fixed list per category** (23 vegetables, 15 fruits, 8 seeds; livestock already used type + breed). "Horse" can't be listed under Vegetables; legacy categories can't be used for new listings. | `catalog.py`, `GET /products/catalog` |
| F3 | **A photo is required, and it is checked against the listing.** In the browser, MobileNet's top-5 guesses are grouped into animal / produce / other. A clear mismatch (an animal when listing potatoes, a fruit under Vegetables, pigs when listing cattle, a non-animal for livestock) **blocks** the listing; if the photo can't be confirmed (or the model can't load) the farmer must tick a confirmation. The result is stored and shown to admins. The API refuses `image_check: "mismatch"` and photos that don't decode. | `farmer-app/vision.js`, `imagenet_groups.js` |
| F4 | **Recommended market price + ±20% rule.** The form shows the market price for the item in the farmer's zone (reference price × zone index; livestock by type, breed and age) and the allowed range, pre-fills it, and refuses prices outside it — on create and on edit, enforced by the server. The hidden "demand" multiplier was removed so the price buyers see can't be pushed outside the range. | `market.py`, `GET /products/market-price` |
| F5 | **ID verification.** Farmers enter their SA ID number at registration. It is checked (13 digits, real date of birth, 18+, citizenship digit, Luhn check digit), stored **encrypted**, shown to the admin for review, and **deleted** when the admin verifies or rejects. Document uploads were removed. | `validators.py`, `admin_router.py`, `account_router.py` |
| F6 | **Gender** is captured at registration (Female/Male, as on the ID) and must match the gender encoded in the ID number. | |

## Admin
| # | Change |
|---|---|
| A1 | The Verification Queue shows **name, surname, gender and ID number**, plus what the ID number encodes (date of birth, age, gender) and a ✓/✗ gender match. **Verify** or **Reject** (with a reason); filters for pending / rejected / verified and farmers / drivers. |
| A2 | Removing a listing **requires a reason** (presets available); the farmer is **emailed** it and the reason is shown on the listing. (Bug fixed on the way: cancelling an order no longer relists a product an admin removed.) |
| A3 | Verified farmers are **emailed** "You're verified – start listing"; drivers "start delivering". Rejected people are emailed the reason and can resubmit corrected details from their app. |
| A4 | The **Price Model page and endpoints were removed**; *Zone Settings* is now its own page. |

## Driver
| # | Change |
|---|---|
| D1 | Validated registration including vehicle type (list) and registration (e.g. `NP 12 AB GP`, `ND 123-456`), plus gender + ID number. |

## Also
| Change | Detail |
|---|---|
| **Returns are reviewed before any refund** | A buyer *requests* a return (reason required, within 48 h of delivery — `AGRILINK_RETURN_WINDOW_HOURS`). The order becomes `return_requested`; admins and the farmer are notified. In the new **Returns** page an admin approves (status `returned`, sandbox refund, both sides emailed) or rejects with a reason (order stays `delivered`, no refund, can't be resubmitted). Automatic refunds for cancelled orders (farmer declined / no driver / unpaid) are unchanged. |
| **Drivers are in the verification queue** | New drivers start `pending`. Until verified they can't see the queue, the route or accept jobs (API returns 403; the app shows the verification banner). Driver reminders go to verified drivers only. Claiming a job is now an atomic update, so two drivers can't both win it. |

## New / changed API
- `POST /auth/register` — new required fields (see above); `gender`, `id_number` for farmer/transport; `vehicle_type`, `vehicle_reg` for transport.
- `POST /auth/login` → `{twofa_required, login_token, sent_to}` when 2FA is on; then `POST /auth/login/2fa`, `POST /auth/login/2fa/resend`.
- `POST /auth/2fa/start`, `/auth/2fa/enable`, `/auth/2fa/disable` (password).
- `GET|POST /me/verification` — status / resubmit identity details.
- `GET /products/catalog`, `GET /products/market-price`.
- `POST /admin/reject/{user_id}`, `POST /admin/products/{id}/remove` (now needs `{reason}`).
- `GET /admin/returns`, `POST /admin/returns/{id}/approve`, `POST /admin/returns/{id}/reject`.
- **Removed:** `/auth/totp/*`, `/auth/login/totp`, `/realtime/vapid-public-key`, `/realtime/push-subscribe|unsubscribe`, `/me/documents*`, `/admin/farmers/{id}/documents`, `/admin/price-model-status`, `/admin/retrain-price-model`, `/products/predict-price`.

## New environment variables
`AGRILINK_SMTP_HOST`, `AGRILINK_SMTP_PORT`, `AGRILINK_SMTP_USER`, `AGRILINK_SMTP_PASSWORD`,
`AGRILINK_SMTP_TLS`, `AGRILINK_MAIL_FROM`, `AGRILINK_OUTBOX_DIR`, `AGRILINK_RETURN_WINDOW_HOURS`.
Removed: `AGRILINK_VAPID_*`. Removed dependencies: `pyotp`, `qrcode`, `pywebpush`.

## Honest limits
- The **photo check runs in the farmer's browser**. It blocks honest mistakes and casual misuse, but someone calling the API directly could still send `image_check: "unconfirmed"`. ImageNet has no class for many local crops (amadumbe, potatoes, spinach), so those usually come back "unconfirmed" and need the farmer's tick. Admins see the check result on every listing.
- **Market prices** are the curated reference figures in `market.py` (dated 2026-09), not live market data — update them as better local prices become available.
- The **ID check** confirms the number is well-formed and consistent with the declared gender and age; it is not a Home Affairs lookup. The admin's name check is still a human judgement.
- **2FA accounts from v0.7** (authenticator app) are not migrated — those users sign in with their password and can turn on email 2FA again.
- isiZulu strings for the new screens cover the main labels only and still need a fluent speaker's review.
