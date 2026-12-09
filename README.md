# AgriLink 🌱

**A farm-to-buyer marketplace that connects small-scale farmers in KwaZulu-Natal with buyers and community drivers.**

Farmers list fresh produce and livestock at fair, market-checked prices. Buyers find, trust and order from them. Local drivers deliver. Built as a web app that works on a basic phone.

![Status](https://img.shields.io/badge/status-prototype%20(v0.9.3)-orange)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-SQLite-009688)
![Payments](https://img.shields.io/badge/payments-sandbox%20only-lightgrey)

> **Status:** a final-year Computer Science project and working prototype. Payments are **simulated** (no real money moves) and the app is meant for demos, pilots and learning, not yet for real transactions. See [Limitations](#limitations).

📚 **Documentation:** start at the **[documentation hub](docs/README.md)**.

---

## Why AgriLink?

Small-scale farmers often sell through middlemen or not at all, while nearby buyers cannot easily tell who is trustworthy, what a fair price is, or how fresh the produce will be on arrival. AgriLink closes that gap for six KZN farming zones: **Ulundi, Empangeni, Richards Bay, Eshowe, Nongoma and Melmoth**.

## How an order works

```mermaid
flowchart LR
    A[Farmer lists produce<br/>price checked vs market] --> B[Buyer orders and pays<br/>sandbox checkout]
    B --> C[Farmer approves<br/>within 15 min]
    C --> D[Driver claims delivery<br/>within 15 min]
    D --> E[Live delivery with<br/>hand-off code]
    E --> F[Buyer rates product,<br/>delivery and farmer]
```

If a step times out, the order is cancelled automatically, stock is restored and the buyer is refunded (sandbox).

## What each role gets

| Role | App | What they can do |
|---|---|---|
| **Buyer** | `buyer-app` | Search and filter listings, see verified-farmer badges, ratings and reviews, voice search, cart and sandbox checkout, live order tracking, return requests, rate after delivery |
| **Farmer** | `farmer-app` | List produce or livestock with a live price preview, photo quality check, manage stock and orders, see earnings and payout settings |
| **Driver** | `transport-app` | See open deliveries on a real map with urgency-weighted routing, claim and deliver with a step tracker, track earnings |
| **Admin** | `admin-dashboard` | Review and flag accounts, moderate listings (with a reason emailed to the farmer), approve returns, view demand and feedback, audit log |

All four apps are installable PWAs with an **English / isiZulu** toggle. A shared home page (`agrilink-frontend/index.html`) is the front door; the admin dashboard is deliberately not linked from it.

## What makes it interesting

- **Freshness engine**: an Arrhenius chemical-kinetics decay model (`k = A·exp(−Ea/RT)`) prices perishables by remaining shelf life; buyer freshness ratings recalibrate it over time. Livestock is deliberately excluded.
- **Fair-price band**: every listing must be within **±20% of a dated, cited Durban wholesale reference price**, enforced on the server. Prices live in an operator-editable CSV ([guide](docs/MARKET_PRICE_GUIDE.md)).
- **Photo check in the browser**: MobileNet (TensorFlow.js) checks that a listing photo matches what is being sold and scores visual quality, with a pixel-heuristic fallback when offline.
- **Urgency-weighted routing** drawn on a real geocoded map (Leaflet + OpenStreetMap).
- **Live updates** over Server-Sent Events; notifications and codes by email.
- **Safety and privacy**: email-verified sign-up, 2FA codes, JWT revocation on password change, rate limiting, encrypted documents at rest, audit-logged moderation, and POPIA-style data export and erasure ([security notes](docs/SECURITY_FIXES.md)).

## Architecture

```mermaid
flowchart TB
    subgraph Browser
        H[Home page] --- B[Buyer PWA]
        H --- F[Farmer PWA]
        H --- T[Driver PWA]
        H --- AD[Admin dashboard]
    end
    Browser -->|static files| N[nginx :5000]
    Browser -->|REST + SSE| API[FastAPI :8000]
    API --> DB[(SQLite volume<br/>data, photos, outbox)]
    API -->|verification codes, notifications| SMTP[Gmail / Resend SMTP]
    Browser -.->|CDN: TF.js, map tiles, Three.js| CDN[(Public CDNs)]
```

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy, SQLite, JWT (python-jose), bcrypt, Pillow, cryptography |
| Frontend | Vanilla JavaScript PWAs, Leaflet, TensorFlow.js (MobileNet), Three.js |
| Deployment | Docker Compose, nginx; Cloudflare Tunnel or Oracle Always Free guides |

## Quick start

### Option A: Docker (recommended)

```bash
cp .env.example .env                 # Windows PowerShell: Copy-Item .env.example .env
# put a long random value in AGRILINK_SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up -d --build
```

Open **http://localhost:5000**. Full guide, email setup and backups: [docs/DOCKER.md](docs/DOCKER.md).

### Option B: run locally

```bash
cd agrilink-backend
python3 -m venv venv && source venv/bin/activate    # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py                                       # demo accounts and sample data
AGRILINK_EXPOSE_OTP=1 python -m uvicorn app.main:app --reload
```

In a second terminal, serve the **whole** frontend folder: `cd agrilink-frontend && python -m http.server 5000`, then open http://localhost:5000. API docs are at http://localhost:8000/docs. Step-by-step: [docs/RUNNING.md](docs/RUNNING.md).

### Demo accounts

| Role | Login |
|---|---|
| Buyer | `buyer@example.com` / `password123` |
| Driver | `transport@example.com` / `password123` |
| Admin (go to `/admin-dashboard/` directly) | `admin@agrilink.co.za` / `admin123` |
| Farmer | register a new farmer account |

> ⚠️ **Demo accounts are public knowledge.** Never run a publicly reachable instance with `AGRILINK_SEED=1` or `AGRILINK_EXPOSE_OTP=1`. The production and tunnel Compose files turn both off, but accounts already in an existing data volume are **not** removed.

## Configuration

Settings come from a `.env` file (copy [`.env.example`](.env.example); never commit the real one). The ones you will touch first:

| Variable | Purpose |
|---|---|
| `AGRILINK_SECRET_KEY` | JWT signing secret. **Required** in Docker |
| `AGRILINK_SMTP_*`, `AGRILINK_MAIL_FROM` | Outgoing email (Gmail app password or Resend). Unset = emails are saved to a local `outbox/` |
| `AGRILINK_SEED` | `1` creates demo accounts and listings. Keep `0` in production |
| `AGRILINK_EXPOSE_OTP` | `1` returns codes in API responses. Demo only |
| `UNPAID_EXPIRE_MINUTES`, `FARMER_APPROVE_MINUTES`, `DRIVER_CLAIM_MINUTES` | Order countdowns (default 15) |

The full variable list is in the [technical reference](docs/REFERENCE.md#configuration-environment-variables); Docker specifics are in [docs/DOCKER.md](docs/DOCKER.md#4-settings-env).

## Documentation

| I want to… | Read |
|---|---|
| Understand the project's purpose and scope | [docs/PROJECT_SCOPE.md](docs/PROJECT_SCOPE.md) |
| Run it on my computer | [docs/RUNNING.md](docs/RUNNING.md) · [docs/DOCKER.md](docs/DOCKER.md) |
| Put it online (free) | [Cloudflare Tunnel](docs/DEPLOY_CLOUDFLARE_TUNNEL.md) · [Oracle Always Free](docs/DEPLOY_ORACLE_FREE.md) |
| Look up settings, features and order rules | [docs/REFERENCE.md](docs/REFERENCE.md) |
| Update reference prices | [docs/MARKET_PRICE_GUIDE.md](docs/MARKET_PRICE_GUIDE.md) |
| See what changed between versions | [docs/CHANGELOG.md](docs/CHANGELOG.md) |
| Read the formal proposal, SRS, SDD and test plan | [docs/README.md](docs/README.md#academic-documents) |

Everything is indexed in the **[documentation hub](docs/README.md)**.

## Project structure

```
agrilink/
├── agrilink-backend/        FastAPI app (app/), routers, models, tests, seed and admin scripts
├── agrilink-frontend/       home page + buyer-app, farmer-app, transport-app, admin-dashboard, branding
├── deploy/                  nginx tunnel config, Caddyfile, tunnel check script
├── docs/                    all documentation (start at docs/README.md)
├── market_prices.csv        operator-editable reference prices (±20% band)
├── docker-compose.yml       local / development stack
├── docker-compose.prod.yml  public server stack (seeding off)
└── docker-compose.tunnel.yml  Cloudflare Tunnel stack (seeding off)
```

## Testing

```bash
cd agrilink-backend
pip install -r requirements.txt
pytest -v
```

The suite covers authentication and roles, validation, listing CRUD, stock and overselling, orders, refunds, deliveries, ratings, pricing and every admin endpoint, using an isolated in-memory database.

> **Known issue:** after the November 2026 market-price update, many fixtures still list produce at the old prices and are rejected by the ±20% rule, so a large part of the suite currently fails at setup. The application itself is unaffected. Fixing the fixtures is the top item on the [roadmap](#roadmap).

## Limitations

- **Payments are simulated.** A Yoco/PayFast-shaped flow runs in sandbox mode; no card is charged. Real payments need a gateway with signed webhooks and independent review.
- **Photo classifier is trained on synthetic reference images**, not real produce photos, so treat its quality score as a prototype.
- **isiZulu text has not been reviewed by a fluent speaker** and some long paragraphs are English only.
- **One API worker.** The rate limiter, live updates and order-timeout sweep run in-process; SQLite is the database.
- **Needs internet in the browser** for map tiles, the Three.js home scene and the TensorFlow model (it degrades gracefully).

## Roadmap

Planned next, roughly in priority order:

1. Repair the test fixtures so the whole suite is green, then add CI (GitHub Actions).
2. Remove default demo passwords from the happy path (generate an admin password on first run).
3. Pin dependencies and add database migrations (Alembic) in place of the column-adder.
4. Serve the API under the same origin as the frontend (nginx `/api` proxy).
5. Durable notification queue and jobs, then a real payment gateway.
6. Real labelled photo dataset for the quality classifier; native-speaker isiZulu review.

More detail: [docs/IMPROVEMENTS_v0.9.2.md](docs/IMPROVEMENTS_v0.9.2.md).

## Team and licence

Final-year project, Department of Computer Science (Group 16). *Add team members and the supervisor here if you want them credited.*

*No licence has been chosen yet. Until one is added, all rights are reserved by the authors.*
