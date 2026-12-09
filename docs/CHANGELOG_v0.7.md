# AgriLink v0.7 / v0.7.1 — feature release + patch

Built on the v0.6 security pass. Every feature has backend tests; the suite is
**123 passed**. The full delivery loop (list → order → pay → approve → accept →
live-track → hand-off → deliver → message) was also verified end-to-end against
a running server, and all four apps load in a browser with no JS errors.

## What was added (by the numbers you chose)

| # | Feature | Backend | Frontend |
|---|---|---|---|
| 1 | **Live driver/order tracking** | driver `POST /deliveries/{id}/location`; buyer `GET /orders/{id}/location` (authorised, in-transit only); last fix stored per order | driver app streams GPS (`watchPosition`) while a delivery is active; buyer "Track" opens a live Leaflet map that moves the driver marker (polls every 8 s) |
| 2 | **Live ETA** | `engine.live_eta` computes ETA from the driver's real position (haversine ÷ avg speed), falling back to the schedule estimate | shown in the tracking modal and on order cards |
| 3 | **Real road routing** | — | driver route map fetches OSRM road geometry, falls back to the straight dashed line offline |
| 4 | **Geofenced arrival** | within 2 km of pickup/drop-off sets `arrived_pickup` / `arrived_dropoff` and notifies the buyer | surfaced via the location feed + "Arriving now" |
| 5 | **Realtime (SSE)** | `GET /realtime/stream?ticket=` (ticket from `POST /realtime/ticket`, v0.7.1) per-user event channel (notifications, messages, location) | apps subscribe on login; toasts + a `agrilink:rt` window event |
| 6 | **Web push** | VAPID + `pywebpush`; `push-subscribe` / `vapid-public-key`; push sent on every notification (disabled cleanly if no keys) | service-worker push + notification-click handlers; "Enable notifications" in settings |
| 7 | **TOTP 2FA** | `pyotp`; `totp/setup` (QR), `totp/enable`, `totp/disable`; login returns a challenge, `login/totp` completes it | QR enrolment modal in settings; login prompts for the 6-digit code |
| 8 | **Delivery hand-off code** | 4-digit code minted on approval; driver must submit it to `deliver`; never exposed to the driver via the queue | buyer sees the code on the order; driver is prompted for it on "Mark delivered" |
| 9 | **Account export + erasure** | `GET /me/export` (JSON of all held data); `DELETE /me` (password-gated, blocked while orders are in flight, anonymises the account and keeps order history intact) | "Delete my account" in settings |
| 11 | **Images as files** | decoded once to disk + a Pillow thumbnail; served by `GET /products/{id}/image?thumb=`; public list no longer inlines base64 | buyer grid uses the image URL (already from v0.6) |
| 12 | **Server-side search/sort** | `GET /products?q=&sort=newest|price_asc|price_desc|name` | (search box wired to pass `q`) |
| 13 | **In-app messaging** | order-scoped `Message`; `GET/POST /messages/order/{id}`, `GET /messages/threads`; participant-only | "Message" buttons on orders/deliveries open a chat modal |
| 14 | **Transparent pricing** | ML model removed; new `app/market.py` gives a dated, cited reference price × freshness × demand × zone × quality; admin status/retrain repurposed | farmer shows "Suggested guide price"; admin panel shows method/source/date |

## Notes & honest limits
- **Web push** needs the three `AGRILINK_VAPID_*` env vars; without them push is
  disabled and the app falls back to in-app + SSE notifications (no crash).
- **Real road routing** and **map tiles** need internet (OSRM + OpenStreetMap
  CDNs); both degrade gracefully offline.
- **Live location** is shared only with the order's buyer, only while in
  transit, and stops at delivery — the same privacy stance as the v0.6 queue fix.
- New Python deps: `pyotp`, `qrcode`, `Pillow`, `pywebpush` (in requirements.txt).
- A migration-free upgrade: `ensure_schema` adds the new columns to an existing
  `agrilink.db` automatically.

## Fixed after release
- **2FA bypass:** the short-lived challenge token returned after the password
  step (`stage: "totp"`) was accepted as a normal access token by
  `get_current_user` and the SSE stream whenever the user's `session_version`
  was 0. Both now reject any token carrying a `stage` claim. Regression test:
  `test_totp_challenge_token_is_not_a_session`.

- **SSE credential in URL:** the stream now uses a 60-second ticket instead of
  the access token (`POST /realtime/ticket`); the old `?token=` form is gone.
- **Rate-limit bypass:** `X-Forwarded-For` is ignored unless
  `AGRILINK_TRUST_PROXY=1`.
- **Database:** `AGRILINK_DATABASE_URL` selects the database (default SQLite).
- Version bumped to 0.7.1; unused `scikit-learn`/`joblib`/`pandas`/`numpy`
  removed from `requirements.txt`; README no longer describes the removed ML model.

## Dropped
- `app/price_ml.py` and its test were removed (replaced by `app/market.py` +
  `tests/test_market.py`). No scikit-learn model is trained any more.
