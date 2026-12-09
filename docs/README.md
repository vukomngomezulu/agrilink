# AgriLink documentation hub

Everything about AgriLink in one place. New here? Read the [project README](../README.md) first, then use the table below.

## I want to…

| Goal | Go to |
|---|---|
| Understand what AgriLink is for and what is out of scope | [PROJECT_SCOPE.md](PROJECT_SCOPE.md) |
| Run it on my computer (Python) | [RUNNING.md](RUNNING.md) |
| Run it with Docker, set up Gmail email, back up my data | [DOCKER.md](DOCKER.md) |
| Share a demo online for free from Windows | [DEPLOY_CLOUDFLARE_TUNNEL.md](DEPLOY_CLOUDFLARE_TUNNEL.md) |
| Host it on a free cloud VM with HTTPS | [DEPLOY_ORACLE_FREE.md](DEPLOY_ORACLE_FREE.md) |
| Change the reference prices or the ±20% rule | [MARKET_PRICE_GUIDE.md](MARKET_PRICE_GUIDE.md) |
| Look up an environment variable, feature or order rule | [REFERENCE.md](REFERENCE.md) |
| Check what is secured and what is still open | [SECURITY_FIXES.md](SECURITY_FIXES.md) |
| See what changed in a version | [CHANGELOG.md](CHANGELOG.md) |
| See what to improve next | [IMPROVEMENTS_v0.9.2.md](IMPROVEMENTS_v0.9.2.md) |
| Read the formal proposal, SRS, SDD and test plan | [Academic documents](#academic-documents) |

## Getting started

1. [PROJECT_SCOPE.md](PROJECT_SCOPE.md): the purpose and the rule for deciding whether a feature belongs.
2. [RUNNING.md](RUNNING.md) or [DOCKER.md](DOCKER.md): get a working copy. Docker is the quickest.
3. [REFERENCE.md](REFERENCE.md): settings and how the main features behave.

## Deploying

| Guide | Best for | Cost |
|---|---|---|
| [Cloudflare Tunnel](DEPLOY_CLOUDFLARE_TUNNEL.md) | Showing a demo from a Windows PC over a temporary HTTPS link; no card or VM | Free |
| [Oracle Always Free](DEPLOY_ORACLE_FREE.md) | A small always-on server with your own domain | Free tier |

Before exposing any instance to the internet: keep `AGRILINK_SEED=0` and `AGRILINK_EXPOSE_OTP=0`, set a long `AGRILINK_SECRET_KEY`, and remove demo accounts from any existing data volume. Payments are simulated; do not accept real purchases.

## Operating

- [MARKET_PRICE_GUIDE.md](MARKET_PRICE_GUIDE.md): edit `market_prices.csv` and restart the API.
- [DOCKER.md](DOCKER.md#gmail-smtp-for-email-notifications-v093-mail-fix): Gmail app-password setup and the email test script.
- [DOCKER.md](DOCKER.md#6-backup-and-restore-do-this-before-you-show-or-update-anything-important): backup and restore.

## Security and quality

- [SECURITY_FIXES.md](SECURITY_FIXES.md): defects found in review, how they were fixed, and the deployment limits that remain.
- [IMPROVEMENTS_v0.9.2.md](IMPROVEMENTS_v0.9.2.md): the v0.9.2 review and a prioritised list of next improvements.

## Version history

See the [changelog](CHANGELOG.md) for a one-line summary per release, linking to each detailed note.

## Academic documents

| Document | Description |
|---|---|
| [Final Year Project Proposal, SRS, SDD and Test Plan (PDF, 180 pages)](Group16_AgriLink_Final_Combined%20documents.pdf) | Department of Computer Science, Group 16, dated 3 November 2026. Covers the problem statement, requirements specification, system design and test plan |

The SRS and SDD describe some things the built prototype does not (for example MySQL, an SMS gateway and a native mobile app). The prototype uses SQLite and a responsive web PWA. See the end of [SECURITY_FIXES.md](SECURITY_FIXES.md) for this reconciliation note.
