# AgriLink v0.9.3 — Oracle Always Free deployment

This is the **same buyer / farmer / driver / admin / FastAPI / Nginx project structure**.
The normal `docker-compose.yml` still starts the local two-container version.
The separate `docker-compose.prod.yml` adds Caddy HTTPS and keeps the API private.

## Pricing data reminder

See `MARKET_PRICE_GUIDE.md`. The bundled pricing CSV is a **dated snapshot**,
not a live market-data service. Refresh observations and verify units/grades
before public launch. The reference ±20% range is mandatory for new or edited listings. Update `market_prices.csv` before deploying.

## Important production limitations

- Checkout in this code is **a simulated payment gateway**. It does not charge or refund real money. Do not accept real purchases until a real processor with signed webhooks is integrated and independently tested.
- The SQLite database, uploaded product images, evidence photos and email outbox are stored in one persistent Docker volume. Back it up regularly. SQLite single worker only: do not add multiple API workers or replicas.
- The 15-minute order deadlines require the single FastAPI container to remain running. Oracle Always Free machines may be unavailable at creation or reclaimed for prolonged idleness. Reminders may be late during downtime.
- Gmail SMTP is subject to Google account quotas and approval, even after the password is correct.
- The in-browser TensorFlow photo helper uses an external CDN in the farmer app; internet access is needed by the browser.
- Do not publish with seeded demo accounts: `docker-compose.prod.yml` forces `AGRILINK_SEED=0`.

## 1. Create the Oracle Cloud VM

- Create an Oracle Cloud account and choose an Always Free **Ubuntu 24.04 ARM64 Ampere A1** VM in your home region, up to 2 OCPUs and 12GB RAM under current Always Free limits. Availability is not guaranteed.
- Create/download an SSH private key, assign a public IP to a public subnet; record the IP.
- In its subnet Security List or Network Security Group allow inbound **TCP 80** and **TCP 443** from `0.0.0.0/0`. Allow **TCP 22 from your IP only** for SSH. Do not open ports 5000, 8000 or database ports.
- If the VM firewall is enabled, also allow 80/443 there, retaining SSH access.

## 2. Free domain and HTTPS

- Register a free hostname with https://www.duckdns.org/ (example: `your-chosen-name.duckdns.org`). Point it to the VM's public IPv4 address.
- Confirm the domain resolves to the VM's public IPv4 address before starting Caddy. If the IP changes, update your DuckDNS record.
- Caddy obtains and renews HTTPS certificates automatically when the DNS hostname resolves to the VM and ports 80 and 443 are reachable.

## 3. Install Docker with Compose on the VM

SSH in from Windows PowerShell, replacing the example key path and IP:

    ssh -i "C:\path\to\your_oracle_private_key.key" ubuntu@YOUR_PUBLIC_IP

Follow the official Docker Engine Ubuntu + Compose plugin installation at:
https://docs.docker.com/engine/install/ubuntu/

Verify:

    sudo docker compose version

## 4. Upload this project to the VM

From Windows PowerShell, in the folder containing this ZIP:

    scp -i "C:\path\to\your_oracle_private_key.key" .\AgriLink_v0.9.3_Oracle_Always_Free_Deploy.zip ubuntu@YOUR_PUBLIC_IP:~/

On the VM:

    sudo apt-get update && sudo apt-get install -y unzip
    unzip AgriLink_v0.9.3_Oracle_Always_Free_Deploy.zip
    cd agrilink-project-v0.9.3
    cp .env.example .env
    chmod 600 .env

Edit `.env` with `nano .env` and set:

    AGRILINK_DOMAIN=your-chosen-name.duckdns.org
    AGRILINK_SECRET_KEY=<a newly generated private secret>
    AGRILINK_SMTP_HOST=smtp.gmail.com
    AGRILINK_SMTP_PORT=587
    AGRILINK_SMTP_TLS=on
    AGRILINK_SMTP_AUTH=login
    AGRILINK_SMTP_USER=<your Gmail sender address>
    AGRILINK_SMTP_PASSWORD=<valid 16-character app password>
    AGRILINK_MAIL_FROM=AgriLink <your Gmail sender address>
    AGRILINK_EXPOSE_OTP=0

Create `AGRILINK_SECRET_KEY` without printing the result, for example by inserting output from
`python3 -c 'import secrets; print(secrets.token_urlsafe(48))'` privately in `.env`.
**Never paste passwords, tokens, private keys or `.env` into chat or GitHub.**
Do NOT set `AGRILINK_DOMAIN` to an HTTPS URL; only use the hostname without scheme or slash.

## 5. Start the production stack

    sudo docker compose -f docker-compose.prod.yml config --quiet
    sudo docker compose -f docker-compose.prod.yml up -d --build
    sudo docker compose -f docker-compose.prod.yml ps
    sudo docker compose -f docker-compose.prod.yml logs --tail=80 caddy

Allow time for Caddy to get the certificate after DNS resolves. Then visit:

    https://your-chosen-name.duckdns.org/
    https://your-chosen-name.duckdns.org/buyer-app/
    https://your-chosen-name.duckdns.org/farmer-app/
    https://your-chosen-name.duckdns.org/transport-app/
    https://your-chosen-name.duckdns.org/admin-dashboard/
    https://your-chosen-name.duckdns.org/api/

The API should return `{"status":"AgriLink API running",...}` at `/api/`.
You can also inspect `/api/docs` (Swagger).

## 6. Create a secure administrator

No demo accounts are created in production. Set up an admin interactively:

    sudo docker compose -f docker-compose.prod.yml exec api python create_admin.py

Enter a real email address and a strong password at the prompts; the password isn't echoed.
After SMTP is working, sign in and enable email-based 2FA. Register fresh farmer, buyer,
and driver accounts with real inboxes to test the workflow.

## 7. Confirm Gmail from the deployed VM

    sudo docker compose -f docker-compose.prod.yml exec api python check_email.py YOUR_REAL_EMAIL@example.com

A message accepted by SMTP is not necessarily delivered; inspect the recipient inbox and spam folder.
Oracle generally blocks outbound TCP port 25 on new tenancies; this project uses 587. If 587 is
also blocked in your environment, use an HTTPS email API with an adapter (not supplied in this ZIP).

## 8. Smoke-test and backups

Check registration / emailed OTP, login, buyer order, simulated payment, farmer approval,
SSE live notification, farmer/driver countdown, product photo upload, image report, admin moderation,
and driver workflow. Test phone browser over HTTPS for voice search.

Back up the **named Docker data volume** regularly (SQLite database + uploaded photos):

    sudo docker compose -f docker-compose.prod.yml stop api
    sudo docker run --rm -v agrilink_data:/data:ro -v "$PWD":/backup alpine sh -c 'cd /data && tar czf /backup/agrilink-data-backup.tar.gz .'
    sudo docker compose -f docker-compose.prod.yml start api

Store backups away from the VM; do not distribute them publicly. Stopping the API ensures
SQLite isn't writing mid-backup. Never use `docker compose down -v`.

## 9. Troubleshooting

- `CERTIFICATE` errors: DNS A record must point to the VM IP, with inbound 80/443 open.
- `502`: verify API and web health and inspect logs with `sudo docker compose -f docker-compose.prod.yml logs api web caddy`.
- Buyer pages load but API fails: ensure HTTPS loads the shared `branding/agrilink.js` code using `/api`, and clear any old PWA/service-worker cache.
- SMTP 535: Google rejected the credentials for the sender account. Check the app password; never share it.
- Order reminders delayed: inspect API scheduler logs and check if the VM/container was running continuously.
- Optional local mode: `docker compose up -d --build` still starts the original 5000/8000 setup.
