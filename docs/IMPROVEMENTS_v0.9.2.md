# AgriLink v0.9.1 source review and v0.9.2 improvements

Reviewed source: four HTML/JavaScript role apps, shared styling/runtime, FastAPI order and payment routes, SQLite models/migrations, background scheduler, email/SSE, and Docker configuration.

## Implemented in this patch

| Area | Previous behaviour | Change |
|---|---|---|
| Navigation (all four roles) | Every render of the buyer/farmer/driver view scrolled to the top, including after an action or changing an orders tab. Page switches felt abrupt. | Shared route transition (190 ms), scroll reset **only when changing major sections**, progress indicator for API loads, visible keyboard focus, `aria-current` on active side navigation, and respect for reduced-motion preferences. |
| Farmer response | Farmer got a notification when a buyer paid, but there was no subsequent reminder if they forgot to approve. | One reminder at **15 minutes since successful payment** for a still-pending paid order. Stores `paid_at` and `farmer_reminded_at`; sends in-app/SSE notification and email via the configured mailer; remains pending, not auto-cancelled. |
| Buyer cancellation | Farmer could cancel orders; buyers had no cancel button for unprocessed orders. | Buyers can cancel their own orders **before farmer approval**. Stock is returned, any paid sandbox payment is marked refunded, both sides are notified, duplicate cancellation is rejected. |
| Farmer order list | No indication of how long a paid pending order has waited. | Show waiting time; after reminder, show a clear warning badge. |
| Buyer order list | A paid pending order looked the same as a not-yet-paid order. | Show “Paid — waiting for the farmer to approve” or the existing unpaid notice, plus a confirmed Cancel order action. |
| Live notifications | SSE was started after interactive login, but not necessarily after restoring a logged-in session from localStorage. | Reconnect the authenticated live notification stream on app startup; refresh buyer/farmer notification counts when new events arrive. |
| Test coverage | No farmer-response reminder or buyer cancellation tests. | Added five integration tests checking reminder threshold, single delivery, unpaid/approved exclusion, buyer cancellation and refund/stock reversal, and cancellation restrictions. |

## 15-minute workflow — precise behaviour

1. Buyer places an order; stock is reserved. The unpaid order expires in 15 minutes if payment is not completed (existing behaviour).
2. Buyer successfully pays (sandbox). The farmer receives **New order to approve** and the approval clock starts at `paid_at`.
3. If the farmer approves inside 15 minutes, the reminder is skipped. The order becomes `accepted` and enters the driver queue.
4. If it remains `pending` for 15 minutes after payment, the backend's ~30-second sweep sends **one** farmer reminder, directing them to **Orders → Pending**. The farmer can approve or decline.
5. A buyer can cancel a `pending` order from **My Orders**. A paid sandbox order is marked refunded, stock is restored and both parties are notified. Cancellation is blocked once the farmer has approved it.
6. The existing driver-claim reminder happens 15 minutes after farmer approval; if unclaimed at 30 minutes, the order is auto-cancelled and marked refunded.

**Reminder delivery:** Notifications are saved to the in-app inbox and pushed to active sessions by SSE. If `AGRILINK_SMTP_HOST` is configured, mail is attempted via SMTP; otherwise email is written to the local outbox/logs only. The in-app reminder works without SMTP. This is a reminder, **not** a promise that the recipient sees an email on an offline device.

**Configuration:** `FARMER_REMIND_MINUTES=15`, `UNPAID_EXPIRE_MINUTES=15`, `DRIVER_REMIND_MINUTES=15`, `DRIVER_CANCEL_MINUTES=30` in root `.env`. For a demonstration set the farmer reminder temporarily to `1` and rebuild/restart the API. Avoid reducing safety-critical windows for actual transactions.

## Recommended next improvements, in priority order

1. **One origin for frontend/API:** nginx proxy `/api` to the FastAPI container and make the browser use same-origin `/api`. This removes the two-port and forwarded-link/CORS problem seen when a web page is opened externally but port 8000 is inaccessible. Test both Docker and local development setups before switching the API base.
2. **Real order notifications:** Add a durable delivery queue and scheduled jobs (database/Redis worker) with retry status. Current SSE is best effort and SMTP uses an untracked daemon thread; the local inbox is durable, but outbound email may be lost if the process exits before SMTP completes.
3. **Improve perceived responsiveness:** Preserve/caches order list data during tab switches, use targeted DOM updates rather than full `innerHTML` redraws, improve skeleton spacing, and apply focus to page headings on route changes for screen readers. Measure on low-powered phones and a throttled mobile connection.
4. **Reduce order API weight:** `_order_out` currently embeds base64 product photos in every order response; use thumbnails/URLs, batched related-product/user lookups, and pagination to avoid N+1 SQL queries and oversized JSON payloads.
5. **Better pending-order management:** Give farmers a clearly prioritized queue sorted by oldest paid orders, a visible response age, and optional escalation to an admin after a configurable window. Decide a fair paid-order expiry/refund policy with users **before** adding automatic cancellation.
6. **Production security and scalability:** Turn off `AGRILINK_EXPOSE_OTP`; remove demo accounts and seed data; use HTTPS, a trusted domain and secret management. For multiple API workers, replace the in-process scheduler/SSE bus and adopt PostgreSQL with Alembic migrations. Prevent simultaneous order state changes through transaction/locking safeguards.
7. **Usability testing:** Test buyer checkout/cancel, farmer approve/decline, driver claim, multilingual labels, accessibility (keyboard/reduced motion), and service-worker updates on at least one small Android device and one desktop browser.

## Running the updated Docker version

* Make a backup before replacing the running project (`DOCKER.md` has the SQLite backup command). Do **not** use `docker compose down -v`.
* The original submitted ZIP contained a root `.env`, which may contain sensitive SMTP/JWT settings. **This improved archive excludes that file.** Copy the supplied `.env.example` to `.env`, create a new random secret key, and add private SMTP settings only to your local file. Never commit or share `.env`.
* On Windows PowerShell from the extracted project folder:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
# Copy the output to AGRILINK_SECRET_KEY= in .env
notepad .env
docker compose up -d --build
```

* Open `http://localhost:5000`, sign in as a buyer and farmer in different tabs, place/pay for an order, wait ~15 minutes, and check the farmer's **Notifications** and **Orders → Pending**. Check `docker compose logs -f api` for unsent local emails; when SMTP is set, check the target inbox.
* `docker compose up -d --build` retains the volume. Existing SQLite databases receive new columns automatically at app startup through `ensure_schema`.

## Verification performed here

* A focused **SQLAlchemy in-memory smoke test** of the real `scheduler.run_sweep` and `lifecycle.cancel_order` functions — PASS (auth and notification delivery were stubbed because their optional packages were unavailable). Verified no reminder at 14 minutes, a single reminder at 16 minutes, no duplicate reminder, paid pending status retained, sandbox refund/stock return on cancellation, and no reminder after cancellation.
* `python -m compileall -q agrilink-backend/app agrilink-backend/tests` — PASS.
* `node --check` on the five changed JavaScript files — PASS.
* Python backend `pytest` — **not run to completion here**: this offline runtime lacks `python-jose` (also `passlib`/`bcrypt`) and cannot install packages. The new tests are included for execution in the project's actual environment.
* No running Docker container, browser login flow, live SMTP inbox, or real payment gateway was tested. Payments remain sandbox-only.
