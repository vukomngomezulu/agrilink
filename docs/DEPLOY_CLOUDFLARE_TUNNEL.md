# AgriLink v0.9.3 — Cloudflare Tunnel on Windows (no card or VM)

This package preserves the existing project structure, 20% price rule, SQLite
volume, images and Gmail SMTP configuration. It adds a **separate** Compose
file for a one-origin tunnel deployment; the normal local Compose file remains
unchanged. This is a **demo/pilot**, not a 24/7 production hosting service.

## Before exposing the project

- Use your **current private `.env`** in this folder (never upload/share it).
- Rotate any Gmail app password or `AGRILINK_SECRET_KEY` previously pasted into chat.
- Keep `AGRILINK_EXPOSE_OTP=0`; the tunnel Compose also forces this setting.
- Do not use seeded/demo accounts for publicly exposed testing. The tunnel
  Compose disables new seeding; existing accounts are **not removed**.
- The tunnel Compose disables automatic demo-farmer removal to protect data.
- Orders and refunds are still **simulated**. Do not accept real money.
- Back up your `agrilink_data` Docker volume if it contains valuable data.
- The tunnel exposes the application to **anyone with its URL**; test with
  fake information, not sensitive personal or financial details.

## 1. Install Cloudflare Tunnel on Windows 10/11

Open PowerShell:

```powershell
winget install -e --id Cloudflare.cloudflared
```

Close and reopen PowerShell, then test: `cloudflared --version`.
Alternative: download cloudflared.exe from Cloudflare's official download page.

## 2. Start the one-URL Docker gateway

In this project folder, verify `.env` exists and contains your SMTP settings.
Run in PowerShell:

```powershell
docker compose down
docker compose -f docker-compose.tunnel.yml up -d --build
docker compose -f docker-compose.tunnel.yml ps
```

**Never use `docker compose down -v`**; that deletes the database/image volume.
Docker needs to stay running while the tunnel is active.

Check the local one-origin gateway (port 8080, API is under `/api`):

- `http://127.0.0.1:8080/`
- `http://127.0.0.1:8080/buyer-app/`
- `http://127.0.0.1:8080/farmer-app/`
- `http://127.0.0.1:8080/transport-app/`
- `http://127.0.0.1:8080/admin-dashboard/`
- `http://127.0.0.1:8080/api/`  -> FastAPI JSON
- `http://127.0.0.1:8080/api/docs` -> OpenAPI docs

You can check API routing with:

```powershell
Invoke-RestMethod http://127.0.0.1:8080/api/
```

If port 8080 is busy, change `127.0.0.1:8080:80` in
`docker-compose.tunnel.yml` to `127.0.0.1:8081:80` and use 8081 below.

## 3. Start a free temporary HTTPS tunnel

Open a **second PowerShell window**. Run:

```powershell
cloudflared tunnel --url http://127.0.0.1:8080
```

Copy the `https://...trycloudflare.com` URL displayed. This is now the
single public origin for all four apps and `/api/`.

Examples:

- `https://YOUR-RANDOM-NAME.trycloudflare.com/buyer-app/`
- `https://YOUR-RANDOM-NAME.trycloudflare.com/api/`

Keep the PowerShell tunnel process, Docker Desktop and Windows computer running.
Quick Tunnel URLs change when restarted, have no uptime guarantee, are
limited to 200 in-flight requests, and **do not support SSE**. This build
uses authenticated in-app notification polling every ~20 seconds for
`trycloudflare.com` URLs. Other real-time event types (chat/location) are
not pushed live via SSE over a Quick Tunnel; manually refresh those views.
Gmail notifications and scheduled order reminders still run in the API.

Official guide: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/

### Restrict the demo to selected testers

Cloudflare Quick Tunnels support an optional `--allowed-mail` list:

```powershell
cloudflared tunnel --url http://127.0.0.1:8080 --allowed-mail your-test-email@example.com
```

The allowed tester must complete Cloudflare's email PIN challenge before
reaching AgriLink. Replace the sample email with your tester's actual email.
This is recommended for early testing with real accounts, but do not mix the
Cloudflare email PIN with AgriLink's own login verification email.

## 4. Test full workflows

1. Open the public HTTPS URL on a **different device/mobile data**.
2. Visit all four application paths; check images and navigation.
3. Register/sign in with a non-demo account and verify the Gmail OTP arrives.
4. Check products and the **mandatory ±20% price rejection** on farmer create/edit.
5. Test order placement with **simulated** payment, the countdown and Gmail reminders.
6. Test an incorrect-image buyer report and admin moderation.
7. Test in-app notifications (~20-second polling on Quick Tunnel).

### Logs

```powershell
docker compose -f docker-compose.tunnel.yml logs --tail=80 api
docker compose -f docker-compose.tunnel.yml logs --tail=80 gateway
```

Do **not** paste tokens, private keys, passwords or OTPs into a public issue/chat.

## 5. Later: stable hostname and live SSE

For live SSE and a stable URL, use a **named Cloudflare Tunnel with a domain
in Cloudflare**. Set its public hostname to route HTTP to
`http://127.0.0.1:8080`. Named tunnels are available on Cloudflare's free
plan, but acquiring a suitable domain may cost money. The local Compose
configuration does not have to change. For production use, also review
security, backups, scaling, and payment processing.

Official guide: https://developers.cloudflare.com/tunnel/get-started/

## Stop or return to local-only

Stop the tunnel with `Ctrl+C` in its PowerShell window. To stop the Docker
stack while keeping the database volume:

```powershell
docker compose -f docker-compose.tunnel.yml down
```

To return to the old localhost ports (5000/8000):

```powershell
docker compose up -d --build
```

This preserves the Compose project name `agrilink` and the named data volume.
