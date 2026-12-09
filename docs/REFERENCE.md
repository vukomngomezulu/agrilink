# AgriLink technical reference

Detailed reference for developers and operators: every environment variable, the core technical features, the market-price rule, order rules and time limits, and the test suite.

For an overview, see the [project README](../README.md). For all other documents, see the [documentation hub](README.md).

> Version-by-version history that used to sit at the top of the README now lives in the [changelog](CHANGELOG.md).

## Configuration (environment variables)

All of these can be set in **`agrilink-backend/.env`** (created from
`.env.example` on the first run with a random secret key), so nothing needs to be
typed in the terminal. Variables set in the terminal override `.env`. Keep `.env`
private — it holds your email API key.

| Variable | Purpose | Default |
|---|---|---|
| `AGRILINK_SECRET_KEY` | JWT signing secret. **Set this in production.** | random per process (sessions reset on restart) |
| `AGRILINK_DOC_KEY` | Key for at-rest encryption of legacy uploaded documents | derived from the secret |
| `AGRILINK_SMTP_HOST` / `_PORT` / `_USER` / `_PASSWORD` / `_TLS` | Outgoing email server (e.g. Resend: `smtp.resend.com`, 587, `resend`, API key). Port 465/2465 = implicit TLS, others STARTTLS; certificates are verified. **Unset = emails are printed in the terminal and saved to `outbox/`** | unset |
| `AGRILINK_MAIL_FROM` | Sender address for emails | `AgriLink <no-reply@agrilink.local>` |
| `AGRILINK_OUTBOX_DIR` | Where local (no-SMTP) emails are saved | `agrilink-backend/outbox` |

**Gmail setup (v0.9.3 mail fix):** set `AGRILINK_SMTP_HOST=smtp.gmail.com`, `AGRILINK_SMTP_PORT=587`, `AGRILINK_SMTP_TLS=on`, `AGRILINK_SMTP_AUTH=login`, and use a Google App Password generated in the Gmail account specified by `AGRILINK_SMTP_USER`. Set `AGRILINK_MAIL_FROM=AgriLink <same-address@gmail.com>`. For detailed setup and `docker compose exec api python check_email.py ...`, see `DOCKER.md`. A Google `535` error means the credentials were rejected, not that the API can fix them.
| `AGRILINK_RETURN_WINDOW_HOURS` | How long after delivery a buyer can request a return | 48 |
| `AGRILINK_GATEWAY_SECRET` | Signs the sandbox payment callback | derived from the secret |
| `AGRILINK_TOKEN_MINUTES` | Access-token lifetime | 720 (12 h) |
| `AGRILINK_EXPOSE_OTP` | `1` = also return reset and 2FA codes in the API response (sandbox demo only) | off |
| `AGRILINK_ORIGINS` | Comma-separated CORS allow-list | localhost:5000/8000 |
| `AGRILINK_RATELIMIT` | `off` disables auth rate limiting | on |
| `AGRILINK_MAX_PENDING_ORDERS` | Max unpaid orders one buyer may hold | 8 |
| `AGRILINK_DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./agrilink.db` |
| `AGRILINK_TRUST_PROXY` | `1` = trust `X-Forwarded-For` for rate limiting (only behind a proxy that sets it) | off |

For a local sandbox demo, start the server with `AGRILINK_EXPOSE_OTP=1` so the
forgot-password screen can show the code (there is no email/SMS in this build);
leave it unset anywhere real.

A freshness-aware digital marketplace connecting small-scale farmers, buyers,
and community transport providers across six KwaZulu-Natal farming zones.

## What's in this build

**Backend** (`agrilink-backend/`) — FastAPI + SQLite, single shared source of
truth for all four apps.

**Four apps** (`agrilink-frontend/`):
- `buyer-app/` — grid marketplace with search/sort/filters, verified-farmer badges, a "verified farmers in KZN" trust strip, a wishlist, a best-deal promo banner, a full product detail page (farmer rating, real reviews, "you might also like", recently viewed), cart, sandbox checkout, orders, freshness ratings with optional written reviews
- `farmer-app/` — list produce or livestock, live price preview, photo quality analysis, edit/remove listings, a dashboard-style revenue card and stats, incoming orders as a data table with cancel
- `transport-app/` — urgency-weighted route on a live geocoded KZN map with KPI tiles, accept/deliver with a 3-step tracker, earnings as a data table
- `admin-dashboard/` — system stats, zone demand chart, farmer verification, buyer/product/order management

A single **home page** (`agrilink-frontend/index.html`) is the front door —
quick-access logins for Farmer/Buyer/Driver sit in the top header, an
interactive 3D scene (Three.js, loaded from a CDN — needs internet) shows the
farmer → transport → buyer flow, and the rest of the page covers what the
project is and how it works, with links to About, FAQ, Privacy Policy,
Cookies Policy, Terms & Conditions, and Contact pages in the footer. Admin is
deliberately not on this page; see Quick start below for how to reach it.

All four role apps have an **EN/ZU language toggle** in the header.

## Core technical features

1. **Arrhenius freshness engine** — real chemical-kinetics decay model
   (`k = A·exp(-Ea/RT)`) for perishable produce categories.
2. **Recalibration feedback loop** — buyer freshness ratings adjust each
   category's effective decay rate over time.
3. **Urgency-weighted routing** — naive-nearest-neighbour vs. urgency-weighted
   comparison, now drawn on a **real geocoded map** (Leaflet + OpenStreetMap,
   actual lat/lng for all six zones) instead of the earlier schematic SVG.
4. **Visual quality analysis — trained ML classifier** — MobileNet
   (pretrained, loaded via TensorFlow.js CDN) for feature extraction, with a
   lightweight nearest-centroid classifier head trained on a small set of
   procedurally generated synthetic reference images (vibrant/uniform vs
   dull/blotchy). This is genuine transfer learning, but the training data
   is synthetic, not photographed produce — retraining the head on a real
   labelled produce-photo dataset is the natural next step. If the model
   can't load (no internet, CDN blocked), the app automatically falls back
   to a pixel-level colour/brightness heuristic and says so on screen.
5. **Sandbox payment gateway integration** — a real Yoco/PayFast-shaped
   checkout flow (create payment -> gateway processing -> confirm), running
   entirely in sandbox mode. No live merchant keys, no card is ever charged.
   See the comment block at the top of `payments_router.py` for exactly
   which two functions to replace with real Yoco/PayFast calls when going
   live.
6. **Livestock as a distinct listing type** — Cattle, Pigs, Chickens, Horses.
   Live animals don't spoil, so they're deliberately **not** run through the
   Arrhenius decay model, and the photo check still applies (it must look like
   the chosen animal type).
7. **Corroboration-weighted trust scoring**, **role-based access control**
   — unchanged from the previous build, still fully tested.
8. **Market price with a ±20% band (Rand)** — `agrilink-backend/app/market.py`
   gives a dated, cited reference price per item, adjusted for the zone (and
   breed/age for livestock). The farmer's own price must be within 20% of it;
   see "Market price and the ±20% rule" below.
9. **Photo check against the listing** — when a farmer uploads a photo (now
   required), MobileNetV2 (pretrained on ImageNet, running in-browser) scores
   visual quality and checks the photo matches what is being listed: an
   animal under Vegetables, a fruit under Vegetables, the wrong livestock type
   or a non-animal for livestock **blocks** the listing. Items ImageNet has no
   class for (amadumbe, potatoes, bunched spinach) come back "unconfirmed" and
   the farmer must confirm the photo.
10. **Stock/quantity tracking** — listings carry a real quantity (kg, or
   head for livestock). Placing an order checks and decrements it
   server-side, so two buyers can no longer both "win" the same limited
   stock; a cancelled order restores the quantity; a listing that sells
   out is automatically unlisted rather than staying orderable at zero.

## Market price and the ±20% rule

`GET /products/market-price` (shown on the farmer's listing form) uses `app/market.py`:

    market_price = reference_price x zone_cost_index        (per kg/bunch, or per animal for livestock)
    allowed      = market_price x 0.8  ...  market_price x 1.2

- The farmer's price must be inside the allowed range when listing and when
  editing; the server refuses anything else. Buyers then see that price minus
  the automatic freshness discount for perishables.
- There is **no public dataset of item-level small-scale market prices**, so the
  reference prices are editable in `market_prices.csv` at the project root, including
  produce, seeds and livestock. The fallback constants in `market.py` are only
  used when a product has no valid CSV row. Every product name in `catalog.py`
  must have a reference price (a test checks this).
- The v0.7 admin "price model" page and endpoints were removed in v0.8.

## Translation coverage (important caveat)

The isiZulu translations cover all primary navigation, headings, form
labels, buttons, and status/badge text across all four apps. They were
written with care but **have not been reviewed by a fluent isiZulu
speaker** — flag this honestly if asked, and get a native-speaker review
before any real-world deployment. A few longer explanatory paragraphs
remain English-only for this phase.

## Order rules, refunds and time limits

- **Livestock listings have no typed name.** The farmer picks the animal type and a breed from a fixed list (`app/catalog.py`, also served at `GET /products/livestock-breeds`); the listing name is generated, e.g. "Nguni Cattle". Free text can't reach the database.
- **Every request field is declared** with an explicit type/range in `app/schemas.py` (zones, categories, payment methods and so on are fixed `Literal` sets), so bad input is rejected with a clear 422.
- **A farmer only sees, and can only approve, orders the buyer has paid for.** Farmer payment settings are now labelled "Payouts".
- **Refunds:** if an order is cancelled after payment (farmer declines, or no driver comes), the payment is marked `refunded`, stock is restored and the buyer is notified. Payments are sandbox-only - no real money moves.
- **15-minute countdowns (v0.9.3):** the farmer has 15 minutes after payment to approve, then a driver has 15 minutes to accept; reminders go out with 10 and 5 minutes left, and when time runs out the order is cancelled and the buyer refunded. A live timer shows on the buyer, farmer and driver screens. Settings: `FARMER_APPROVE_MINUTES`, `DRIVER_CLAIM_MINUTES`, `REMINDER_MINUTES_LEFT`.
- **Driver timer** (runs in the backend every 30 s, `app/scheduler.py`): an approved order nobody claims gets a reminder to drivers after 15 min and is cancelled + refunded after 30 min. An unpaid order is released after 15 min. Change the limits with environment variables before starting the server, e.g. for a quick demo (PowerShell):
  `$env:FARMER_APPROVE_MINUTES=3; $env:DRIVER_CLAIM_MINUTES=3; $env:REMINDER_MINUTES_LEFT='2,1'; uvicorn app.main:app --reload --port 8000`
  (`UNPAID_EXPIRE_MINUTES` and `AGRILINK_DISABLE_SCHEDULER=1` also exist.)
- **Delivery estimate:** buyers see an estimated delivery window (farmer response + driver wait + road time at ~40 km/h + handling). It is an estimate, not live tracking.
- **Buyer payment:** card number/expiry/CVV are validated in the browser and never sent - only the last 4 digits and brand reach the server. Sandbox test cards: `4242 4242 4242 4242` succeeds, `4000 0000 0000 0002` is declined.

## Automated tests

`agrilink-backend/tests/` — pytest tests against an isolated in-memory
database (nothing touches your real `agrilink.db`). Covers auth/roles,
password reset (expiry, single-use tokens, email enumeration), input
validation (negative prices/quantities), listing CRUD and the
verified-farmer flag, stock decrement and the overselling fix (including two
buyers racing for the same limited stock), cancel restoring stock, delivery
accept/deliver, earnings, ratings/reviews, the reference-price method (item
differentiation, quality sensitivity, freshness monotonicity),
and every admin endpoint. Run from `agrilink-backend/`:
```bash
pip install -r requirements.txt
pytest -v
```

> **Known issue:** since the November 2026 market-price update, many fixtures list produce at the old prices and are rejected by the ±20% rule, so a large part of the suite fails at setup. See the README roadmap.

## Scope

Deliberately limited to six KZN farming zones (Ulundi, Empangeni, Richards
Bay, Eshowe, Nongoma, Melmoth). Still explicitly NOT built: multi-province
expansion, and a CNN trained on real labelled produce photography (see
point 4 above for what's actually running today).

## Quick start

```bash
cd agrilink-backend
python3 -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
AGRILINK_EXPOSE_OTP=1 python -m uvicorn app.main:app --reload   # OTP on-screen for the sandbox demo
```
Confirm at http://localhost:8000/docs, then in a second terminal, serve the
**whole** `agrilink-frontend` folder as one static site (not each app
separately) so the home page's links to each app resolve:
```bash
cd agrilink-frontend && python -m http.server 5000
```

| App | URL | Login |
|---|---|---|
| **Home (start here)** | :5000 | — pick your role |
| Buyer | :5000/buyer-app/ | buyer@example.com / password123 |
| Farmer | :5000/farmer-app/ | register a new farmer (no demo farmer since v0.9.3) |
| Transport | :5000/transport-app/ | transport@example.com / password123 |
| Admin (not linked from the home page — go direct) | :5000/admin-dashboard/ | admin@agrilink.co.za / admin123 |

The home page (`:5000`) is the single front door: it asks whether you're a
farmer, buyer, or driver and sends you to the matching app. Admin is
intentionally left off that page — it's an internal/staff surface, so it's
reached only by going to `/admin-dashboard/` directly.

**The Transport app's map and the Farmer app's ML classifier both need an
internet connection** (they load OpenStreetMap tiles and the MobileNet
model from public CDNs respectively). Both degrade gracefully if offline —
the map shows a clear "unavailable" message, and the quality classifier
falls back to the pixel heuristic — but test with real internet access
before presenting.

**Known-good fix already applied:** `bcrypt<4.1.0` is pinned in
`requirements.txt` — a newer bcrypt breaks `passlib` password verification.

**Browser note:** Brave's Shields can silently block localhost cross-port
requests. Use Edge/Chrome for testing.
