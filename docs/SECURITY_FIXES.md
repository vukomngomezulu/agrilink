# AgriLink — Security & correctness fixes (v0.6)

Every issue raised in the code review has been fixed, with a test proving it.
The suite is green at **108 passed** (was 98), and each fix was also confirmed
by re-running the original exploit against a live server — all now blocked.

## Critical security

| # | Issue | Fix | Where |
|---|---|---|---|
| A1 | Password-reset OTP returned in the API response → anyone could reset any account (incl. admin) | OTP never returned by default; logged server-side; generic, enumeration-safe reply; opt-in `AGRILINK_EXPOSE_OTP=1` for sandbox only | `routers/auth_router.py` |
| A2 | Hard-coded JWT secret in source → forge a token for anyone | Secret read from `AGRILINK_SECRET_KEY`; random ephemeral fallback + warning; no committed default | `auth.py` |
| A3 | No token revocation; 7-day tokens survived password change | `session_version` on the user, embedded in the token and checked on every request; bumped on password change/reset; default TTL cut to 12 h | `auth.py`, `models.py`, `auth_router.py` |
| A4 | Every driver saw every buyer's name + home address in the open delivery queue (POPIA) | Queue shows first name only and no address until a driver has *claimed* the job | `routers/deliveries_router.py` |
| A5 | Stored XSS via `image_base64` / document `data` injected into `src` | Strict base64-data-URL validation at the API; `safeDataUrl()` guard on every `src` in the front-ends | `schemas.py`, `routers/account_router.py`, `branding/agrilink.js`, all apps |
| A6 | Buyer's own client marked its payment "paid" (no gateway, no signature) | Outcome decided server-side at checkout and applied through a signed callback the browser can't forge; `/confirm` is now status-only | `routers/payments_router.py` |

## Business logic / data integrity

| # | Issue | Fix |
|---|---|---|
| B1 | Verification gating not enforced (SRS says listings hidden until verified) | Unverified farmers get 403 on create; public list shows verified farmers only |
| B2 | ML model priced stale produce ~10× (used order *total* as unit price, and stored *urgency* as *freshness*) | Train on per-unit price and true freshness; stale produce now prices **below** fresh |
| B3 | Returned orders were never refunded | `return_order` refunds the payment and notifies the buyer |
| B4 | Unpaid orders locked stock indefinitely | Per-buyer cap on open unpaid orders (`AGRILINK_MAX_PENDING_ORDERS`) |
| B5 | Admin "remove" was reversible by the farmer; no audit log | `admin_removed` flag blocks relisting; append-only `AuditLog` for verify/remove/retrain/zone, readable at `GET /admin/audit-log` |
| B6 | Farmer could move a listing into an admin-disabled zone via edit | Edit now checks the zone is active |
| B7 | Non-atomic stock decrement (oversell risk on a concurrent DB) | Conditional `UPDATE ... WHERE quantity >= qty` with a row-count check |

## Fundamentals

- **Document encryption at rest** (SRS 3.3.2) — Fernet via `app/crypto.py`; decrypted only for owner/admin reads.
- **CORS** locked to an allow-list (`AGRILINK_ORIGINS`) instead of `*` with credentials.
- **Rate limiting** on login / forgot-password / verify-otp (`app/ratelimit.py`).
- **Pagination** on `GET /products`, and photos served by reference (`GET /products/{id}/image`) instead of inlining base64 — the list dropped from ~6 MB to ~2 KB.
- **N+1** removed from the public product list (one farmer lookup, not one per row).
- **`datetime.utcnow()`** (deprecated) replaced with a central `utcnow()` helper.
- ML `predict-price` now requires authentication.

## New tests (regressions)

`test_security.py` (rate limiter, OTP-not-leaked, forged-token rejected), plus
in existing files: session revocation on password change & reset, unverified
farmer can't list, unverified listing hidden, XSS image rejected, admin-removed
listing can't be relisted, PII masked in the delivery queue, refund on return,
and `predict-price` requires auth.

## Still open (not code — documentation reconciliation)

The SRS/SDD still describe **MySQL**, an **SMS gateway**, a **native mobile
app**, and features not in this build (in-app messaging, admin-creates-admin,
group orders/swaps, pre-orders). The build is SQLite + a responsive web PWA.
Either implement these or amend the specification so the documents match the
system — this was flagged as a professionalism/accuracy problem, not a bug.

## Addendum (v0.7 patch): 2FA challenge token accepted as a session

| # | Issue | Fix | Where |
|---|---|---|---|
| C1 | After the password step of a 2FA login, the API returns a challenge JWT (`sub`, `stage: "totp"`). `get_current_user` and `user_from_token` didn't check `stage`, and a missing `sv` claim defaults to 0, so for any user who had never changed their password the challenge token worked as a full session (REST and SSE). Password alone therefore bypassed 2FA. | Both functions reject any token with a `stage` claim; only `/auth/login/totp` can exchange it. | `auth.py` |

Regression test: `test_security.py::test_totp_challenge_token_is_not_a_session`
(fails without the fix).

| # | Issue | Fix | Where |
|---|---|---|---|
| C2 | The SSE stream took the long-lived access token in the URL (`?token=`), where it can leak into server/proxy logs and browser history. | `POST /realtime/ticket` issues a 60-second, single-purpose ticket; `/realtime/stream?ticket=` accepts only that. Access tokens and 2FA challenge tokens are refused there. The client fetches a fresh ticket on every (re)connect and disconnects on logout. | `auth.py`, `routers/realtime_router.py`, `branding/agrilink.js` |
| C3 | The rate limiter trusted the client-supplied `X-Forwarded-For` header, so an attacker could rotate it to get a fresh bucket per attempt and brute-force logins/OTPs. | The header is ignored unless `AGRILINK_TRUST_PROXY=1` (set it only behind a proxy that overwrites the header). | `ratelimit.py` |

Tests added for C2/C3 are in `test_security.py`. Suite: **123 passed**.

## Deployment notes (not bugs, but limits to know)

- The rate limiter, the SSE pub/sub and the order-sweep thread are
  **in-process**: run a single API worker, or move them to Redis/a job queue
  before scaling out.
- `AGRILINK_DATABASE_URL` now selects the database (default: the local SQLite
  file). `ensure_schema` is a stop-gap column adder; use real migrations
  (e.g. Alembic) for a production database.
