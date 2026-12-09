# AgriLink v0.9.3 — Editable market prices and mandatory ±20% restriction

## Why this change

Farmers **cannot freely set a product price**. The reference comes from the `market_prices.csv` file in the **project root folder** (the same folder as `docker-compose.yml`). The API **rejects** new listings and price edits outside ±20%. The farmer UI shows the same limits before submitting. Changing the frontend cannot bypass the backend restriction.

## Edit prices yourself (Windows PowerShell)

In your AgriLink project folder, open the editable file with Excel or Notepad:

```powershell
notepad market_prices.csv
```

For example, change the `Vegetables,Potatoes` reference from `6.57` to `8.00` **only if you have reliable evidence for R8/kg**. Then the limits become **R6.40 to R9.60 per kg**. Keep the column headers and product names unchanged.

Use these columns:

- `category`: `Vegetables`, `Fruits`, `Seeds`, or `Livestock`
- `name`: exactly as shown in the product catalog (e.g. `Potatoes`, `Bananas`, `Maize Seed`, `Cattle`)
- `price_per_kg_zar`: price in South African Rand **per kilogram**, not per crate, per fruit, or per animal
- `as_of`: reference date in `YYYY-MM-DD` format, no future dates
- `source`: the actual market source or `Operator estimate (unverified)`
- `source_url`: optional source URL
- `note`: describe grade, market type, quantity or unit assumptions

For **livestock**, `price_per_kg_zar` is **R per kg live weight**. The displayed animal reference also considers age/size and breed (the existing algorithm). Do **not** put the full price of one cow in that column. Seeds use R/kg. `Spinach Bunches` is still quoted per kg, **not per bunch**.

Each product has one row. Existing dated Durban wholesale observations were retained; other products are explicitly marked as unverified operator estimates. Do not claim an estimate is an observed price without a valid source.

## Make the changes take effect

The CSV is mounted **read-only** into Docker from your current project folder by both Compose files. This means you do not have to rebuild the project or copy the CSV into the Docker container. Restart the API so its one-time price cache reloads:

```powershell
docker compose restart api
```

Then sign into the farmer application, choose a product and see the updated reference and allowed price band. If the frontend remains open, refresh the browser. Test a price outside the band: it must be rejected.

For Oracle production, use `docker compose -f docker-compose.prod.yml restart api` after updating the CSV on the server. On initial use of this new version, run `docker compose up -d --build` once so the bind mount and code are installed.

## Safety and limitations

- Editing the market CSV changes the rules for **new and edited** listings; it **does not automatically reprice existing listings** or completed orders. Review old listings manually if they are now outside the range.
- The reference file is manually maintained, **not a live market feed**. Date stamps and origins matter. Values more than 14 days old are labelled old; the backend still enforces ±20% until an operator refreshes them.
- The bundled CSV has fallback estimates for produce without quotations, seeds, and livestock. Update these to reliable sources before public deployment.
- Keep the file in the project root; do not rename the CSV, change its headers, or delete its lines. An invalid/missing row may fall back to an older internal estimate, which will still have a ±20% restriction but may not be accurate. Back up the file before editing.
- Use an evidence-backed reference that represents the unit, grade and market you want AgriLink to regulate. Durban wholesale quotes are not guaranteed farm-gate values.

## Price example

| Market reference | Minimum (80%) | Maximum (120%) |
|---:|---:|---:|
| R8.00/kg | R6.40/kg | R9.60/kg |
| R12.00/kg | R9.60/kg | R14.40/kg |
| R20.00/kg | R16.00/kg | R24.00/kg |

Only you, as the operator with access to the project files, can change market references. Farmers cannot edit them from the app.
