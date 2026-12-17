# Supplier Directory UI

## Overview

The Supplier Directory is a web-based interface for managing TrackFlow's centralized supplier registry. It connects to the **Supplier Management API** (FastAPI + TinyDB) to provide Carlos Vega and Ana Whitfield with a single, unified view of suppliers across USA and Spain operations.

## Features

- 📊 **Dashboard Stats**: Quick view of total suppliers, active count, and geographic breakdown
- 🔍 **Smart Filtering**: Filter by country (USA/Spain) and product category
- 📋 **Supplier List**: View all suppliers with key information at a glance
- ➕ **Create Suppliers**: Add new suppliers to the directory with validation
- ✏️ **Edit Suppliers**: Update supplier details (name, categories, contact info, etc.)
- 💰 **Quick Rate Updates**: Update per-shipment rates with automatic timestamp recording
- ⊘ **Status Management**: Suspend or reactivate suppliers instantly
- 🔐 **Data Validation**: Client-side validation with server-side enforcement
- ⏱️ **Audit Trail**: See when each supplier was last updated

## Directory Structure

```
uis/application/app/suppliers/
├── index.html          # Main application HTML
├── suppliers.js        # Application logic and API integration
└── README.md          # This file
```

## Getting Started

### 1. Start the API

First, ensure the Supplier Management API is running on `http://localhost:8000`:

```bash
cd services/api
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 2. Open the UI

Open the HTML file in your browser:

```bash
# Using VS Code
code uis/application/app/suppliers/index.html

# Or open in your browser
open file:///workspaces/swill718-company-monorepo/uis/application/app/suppliers/index.html
```

The application will load automatically when the page opens and fetch supplier data from the API.

For the live dashboard, use the reverse proxy rather than opening the HTML file:

```bash
cd uis/application/app/suppliers
python proxy_server.py
```

With the API running on port 8000, open `http://localhost:3000/`. The proxy
serves the dashboard and forwards `/api/` requests to the API on the same
browser origin.

The dashboard loads its JavaScript as a deferred classic script, so legacy
inline action handlers can resolve their functions as well as the current
direct click listeners. The script URL is versioned to avoid reusing the
previous cached module. After updating an already-open dashboard, reload it.

The dashboard requires an API account. Use **Create an account** on the sign-in
panel or sign in with an existing account; the access token is stored in
localStorage and attached to supplier and profile API requests. The local proxy
forwards `/auth/` and `/profiles/` to FastAPI, so use the HTTP dashboard served
by `proxy_server.py` rather than opening the HTML file directly.

### Action regression checks

From the repository root, reuse the website's installed Playwright tooling:

```bash
NODE_PATH="$PWD/uis/website/node_modules" node --test uis/application/app/suppliers/actions.test.cjs
```

Set `CHROMIUM_PATH` if using an existing Chromium installation. The supplier
dashboard must be running on port 3000; `SUPPLIER_URL` can override its URL.
These browser checks use fictional, intercepted API responses and never
modify the supplier database. They cover current and legacy inline buttons,
edit/save feedback, suspend/activate confirmation and cancellation, rate
updates, invalid rates, and browser errors.

Verified on 2026-12-11 in Chromium: both current and legacy-handler scenarios
passed with no browser errors.

## Usage Guide

### View All Suppliers

The supplier list displays automatically on page load. Each row shows:
- **Name**: Supplier trade name
- **Country**: USA or Spain
- **Categories**: Services/products offered (e.g., "Last Mile Carrier", "Packaging Materials")
- **Rate**: Per-shipment cost in the appropriate currency (USD or EUR)
- **Status**: Active (✓) or Suspended (⊘)
- **Last Updated**: When the rate or status was last changed
- **Actions**: Edit, Toggle Status, or Update Rate buttons

### Filter Suppliers

#### By Country
1. Click the **Country** dropdown
2. Select "USA" or "Spain"
3. The list updates instantly

#### By Category
1. Click the **Category** dropdown
2. Select a service type (e.g., "Last Mile Carrier", "Reverse Logistics")
3. The list shows only suppliers offering that service

#### Clear Filters
Click **Clear Filters** to reset all filters and see all suppliers.

### Add a New Supplier

1. Click **+ New Supplier** button
2. Fill in required fields:
   - **Supplier Name**: E.g., "OnTrac"
   - **Country**: Select USA or Spain
   - **Categories**: Check one or more services offered
   - **Rate per Shipment**: Cost per unit
3. Optionally fill in:
   - **Status**: Default is "Active"
   - **Service Zone**: Geographic coverage (e.g., "West Coast")
   - **Contact Email**: Support email address
   - **Notes**: Internal operational notes
4. Click **Save Supplier**

**Note**: Currency (USD or EUR) is automatically set based on the selected country.

### Edit a Supplier

1. Find the supplier in the list
2. Click the **✎ Edit** button
3. Update any fields
4. Click **Save Supplier**

The `updated_at` timestamp is automatically recorded.

### Update a Supplier's Rate

Quick way to update just the rate without opening the full edit form:

1. Find the supplier in the list
2. Click the **$ Rate** button
3. Enter the new rate in the prompt
4. The supplier updates and the timestamp is recorded

This is useful for quick price negotiations without opening the full editor.

### Toggle Supplier Status

Suspend or reactivate suppliers:

1. Find the supplier in the list
2. Click **⊘ Suspend** or **✓ Activate** button
3. The status changes immediately

**Why suspend instead of delete?**: Suspension preserves the supplier record for audit trails and incident history without removing them from the directory.

## Dashboard Statistics

The stats bar at the top shows:

| Stat | Meaning |
|------|---------|
| **Total Suppliers** | All suppliers in the system |
| **Active** | Suppliers with status = "active" |
| **USA** | Suppliers in United States |
| **Spain** | Suppliers in Spain |

Stats update automatically when suppliers are added, edited, or their status changes.

## Validation

### Client-Side (Browser)
- Required fields are marked with *
- Invalid inputs show error messages in red
- Forms cannot be submitted with errors

### Server-Side (API)
If the API rejects input, you'll see an error message like:
- "USA suppliers must use USD currency"
- "Invalid categories"
- "Rate must be greater than 0"

These validations prevent bad data from entering the database.

## Example Workflows

### Scenario 1: "What carriers operate in Spain?"

1. Click **Country** dropdown
2. Select "Spain"
3. The list shows all 6 Spain suppliers
4. To see only last-mile carriers: also select "Last Mile Carrier" in **Category**

**Result**: Shows MRW España, SEUR, DHL Express España, Nacex (all with "carrier_last_mile" category)

### Scenario 2: "OnTrac negotiated a better rate"

1. Find "OnTrac" in the list (or filter Country = "USA")
2. Click **$ Rate** button
3. Enter new rate (e.g., "5.95")
4. The supplier updates with new timestamp

**Result**: Rate changes to 5.95 USD with timestamp showing when the change was made.

### Scenario 3: "SAP WM Cloud isn't working out. Suspend it."

1. Find "SAP WM Cloud" in the list
2. Click **⊘ Suspend** button
3. Status changes to "Suspended" (shown with ⊘ badge in red)

**Result**: The supplier remains in the directory for audit purposes but won't be used for new contracts.

### Scenario 4: "Add a new packaging vendor in Spain"

1. Click **+ New Supplier**
2. Fill in:
   - Name: "EcoPack Solutions"
   - Country: Spain (auto-sets currency to EUR)
   - Categories: Check "Packaging Materials"
   - Rate: 0.35
   - Service Zone: "Zaragoza"
   - Contact: "sales@ecopacks.es"
   - Notes: "Pilot program Q1 2025"
3. Click **Save Supplier**

**Result**: New supplier appears in list with ID #16, timestamp of creation, and status "active".

## Troubleshooting

### "API Connection Failed"

**Problem**: You see "Failed to load suppliers. Make sure the API is running..."

**Solution**: 
1. Check API is running: `curl http://localhost:8000/health`
2. If not running, start it: `python -m uvicorn main:app --host 0.0.0.0 --port 8000` in `services/api/`
3. Reload the page

### "No suppliers showing even though the API is running"

**Problem**: The list is empty or only shows some suppliers.

**Solutions**:
1. Check filters are cleared (click **Clear Filters**)
2. Check the API has seeded data: `curl http://localhost:8000/api/suppliers`
3. If database is empty, restart the API and it will re-seed

### "Currency doesn't match the country"

**Problem**: Form shows error like "USA suppliers must use USD"

**Solution**: 
Currency is set automatically based on country selection. Just choose the correct country and currency will update automatically.

### "Can't save a supplier"

**Problem**: Form won't submit or shows validation errors.

**Solution**:
- Ensure all required fields (*) are filled
- Check all field values are correct:
  - Rates must be > 0
  - Countries must be "USA" or "Spain"
  - At least one category must be selected
  - Email (if provided) must be valid
- Check the error messages shown in red
- If still failing, check browser console (F12) for detailed errors

## Technical Details

### Architecture

```
UI (HTML/JavaScript) → API (FastAPI)
         ↓
      Fetch API
         ↓
  http://localhost:8000/api/suppliers
         ↓
  TinyDB (suppliers.json)
```

### API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/suppliers` | List all suppliers |
| GET | `/api/suppliers/{id}` | Get specific supplier |
| POST | `/api/suppliers` | Create new supplier |
| PATCH | `/api/suppliers/{id}` | Update supplier (or rate/status) |
| DELETE | `/api/suppliers/{id}` | Delete supplier |
| GET | `/api/suppliers/filter/country?country=USA` | Filter by country |
| GET | `/api/suppliers/filter/category?category=carrier_last_mile` | Filter by category |

### State Management

The application loads suppliers once on page load, then:
- Filters are applied client-side (no extra API calls)
- Create/Edit/Delete operations fetch data again to stay in sync
- Stats update based on the current filtered view

### Session Storage

All data is stored in the API's TinyDB database (`services/api/data/suppliers.json`). The UI does not persist any data locally.

## Development Notes

### Adding Features

1. **New field on suppliers**: Add to form in `index.html`, handle in `suppliers.js`
2. **New filter**: Add dropdown in HTML, add filter logic to `applyFilters()` function
3. **New action**: Add button in table, create handler function

### Styling

The application uses inline CSS for simplicity. To modify styles:
- Edit the `<style>` section in `index.html`
- Use Tailwind classes (not currently loaded, but HTML is compatible)
- Or integrate with an existing CSS framework

### CORS

The API includes CORS headers, so the UI can make requests from any origin. For production, restrict `allow_origins` in the API configuration.

## Future Enhancements

- 📈 Trend charts for rate changes over time
- 🔔 Alerts for suspended suppliers or rate changes
- 📊 CSV export of supplier list
- 🔑 User authentication and role-based access
- 📝 Change history/audit log per supplier
- 🗺️ Geographic mapping of service zones
- 🤝 Supplier performance metrics (incident rate, delivery times)
- 📧 Email notifications on status changes

---

**Built for TrackFlow by the Tech Team** | Milestone 09: Lightweight Storage API
