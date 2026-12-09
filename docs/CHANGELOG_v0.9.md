# AgriLink v0.9.1 — settings in a `.env` file

- The backend now reads its settings from **`agrilink-backend/.env`**, so the
  Resend key and other settings no longer have to be typed into the terminal
  each time. The file is created from `.env.example` on the first run with a
  random secret key; settings typed in the terminal still win.
- On start the server prints one line saying where settings came from and
  whether email is really being sent (or warns if a Resend key doesn't start
  with `re_`).
- `.env` is private and is **not** included when the project is zipped; a
  `.gitignore` keeps it out of git too.
- The test suite ignores any real `.env` (175 tests pass).

# AgriLink v0.9.0 — email-verified sign-up, admin flagging, buyer ratings

Built on v0.8.0. Backend suite: **171 passed**. The flows below were also walked
in a real browser against a running server whose emails went out over SMTP
(STARTTLS + login, exactly as with Resend) to a local test mail server; every
verification code in that run was read from the delivered email (26/26 checks,
17 emails delivered, no JavaScript errors).

## Email sending — tested and hardened
| | |
|---|---|
| Tested | STARTTLS (Resend port 587) ✅ · implicit TLS (port 465) ✅ · wrong API key → failure printed, app keeps running ✅ · untrusted certificate refused ✅ · no SMTP settings → terminal + `outbox/` ✅ |
| Fixed | STARTTLS now **verifies the mail server's certificate** (it didn't before); port 465/2465 (implicit TLS) is supported; each send is logged as `[mail] sent "…" to …` or `[mail] SMTP send to … failed: <reason>`. |
| New | **`python check_email.py you@example.com`** sends one test email with your settings and prints `OK` or the exact error. |

## Registration and verification
- **No SA ID number.** Farmers and drivers give **gender and date of birth**
  (18–100 years old, checked in the form and by the server). Buyers aren't asked.
- **Verification by email code.** After *Create account* the person sees "Check
  your email" and gets a 6-digit code (10-minute expiry, 5 attempts, *Send a new
  code*). Entering it confirms the email, marks the account **verified**, signs
  them in and sends a welcome email. Farmers can list and drivers can take
  deliveries straight away — no waiting for an admin.
- Signing in before confirming the email sends a fresh code and shows the same
  step. Registering again with an unconfirmed email replaces that attempt (to fix
  a typo); a confirmed email can't be registered twice.
- Accounts from older builds (and the seeded demo accounts) keep working.

## Admin review and flagging
- **User Review** (was the Verification Queue) lists farmers and drivers with
  name, surname, gender, date of birth and age, email confirmed ✓/✗, phone,
  address, zone, vehicle (drivers), and activity (listings, orders, rating).
  Filters: all / verified / flagged / email not confirmed; farmers / drivers; search.
- **Flag** an account with a reason (required, min 10 characters; presets
  provided). The reason is **emailed**, shown to the person in a banner, and
  the account is restricted: a **farmer's listings are hidden** and they can't
  list; a **driver can't see or accept deliveries**; a **buyer can't place
  orders** (buyers can be flagged from the Buyers page).
- **Remove flag** restores the account and emails the person.
- Removed: ID decryption, `/admin/reject`, `/me/verification` resubmission.

## Buyer ratings after delivery
- The buyer's home page prompts "Rate your delivery". The rating asks for stars
  for **the product** (quality and freshness), **the delivery**, **the farmer**
  and **the AgriLink app experience**, plus optional comments on the product
  and on the app.
- Product ratings are shown on the product page; the driver's delivery rating
  feeds their profile; the farmer is notified; the product rating still feeds the
  freshness-model recalibration.
- Admin **Feedback** page: averages for app / products / deliveries / farmers,
  the app-rating breakdown (1–5★), lowest-rated products, and buyers' comments
  about the app. The app rating is also on the Overview.

## Also
- Confirmation dialogs now show the confirm button in the primary style (it
  looked the same as *Cancel*).

## API changes
- `POST /auth/register` → `{verification_required, verify_token, sent_to}` (no session).
- New: `POST /auth/register/verify` `{verify_token, code}` → session;
  `POST /auth/register/resend` `{verify_token}`.
- `POST /auth/login` → same `verification_required` response if the email isn't confirmed.
- New: `POST /admin/flag/{user_id}` `{reason}`, `POST /admin/unflag/{user_id}`
  (`/admin/verify/{id}` kept as an alias), `GET /admin/verification-queue?role=farmer|transport|buyer`, `GET /admin/feedback`.
- `POST /orders/rate` adds `product_value`, `delivery_value`, `app_value`, `app_comment`
  (`freshness_value` / `driver_value` still accepted).
- Removed: `POST /me/verification`, `POST /admin/reject/{id}`.

## Limits
- An email code proves the person controls the address, not who they are. The
  admin review + flag is the safety net, and ratings build trust over time.
- Resend's free plan allows 100 emails a day; every account, order and rating
  event sends one. If you hit the cap, switch notification emails off by default.
- From `onboarding@resend.dev`, Resend only delivers to your own account's
  address — verify a domain before inviting real users.
