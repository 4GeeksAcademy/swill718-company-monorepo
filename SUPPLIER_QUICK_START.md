# Supplier Management System — Quick Start Guide

**Get the supplier directory running in 5 minutes**

---

## ⚡ 30-Second Overview

**Problem Solved**: No more out-of-sync spreadsheets. Carlos and Ana now share one centralized supplier database with real-time updates, automatic timestamps, and validation.

**Technology**: FastAPI (API) + TinyDB (database) + Vanilla JS (UI)

**Status**: ✅ Ready to use — All 15 suppliers pre-loaded

---

## 🚀 Quick Start (5 minutes)

### 1. Start the API

```bash
cd services/api
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

**You'll see**:
```
✓ Seeded database with 15 suppliers at ...services/api/data/suppliers.json
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 2. Open the UI

In your browser, go to:
```
file:///workspaces/swill718-company-monorepo/uis/application/app/suppliers/index.html
```

**You'll see**:
- Dashboard with stats (Total suppliers, Active count, USA/Spain breakdown)
- Table of all 15 suppliers with rates, categories, and status
- Filters for country and category
- "+ New Supplier" button

### 3. Test an operation

**Try this**:

1. Find "OnTrac" in the table (USA, Last Mile Carrier, $6.10)
2. Click the **$ Rate** button
3. Enter `5.95` in the prompt
4. Watch the rate update instantly with a new timestamp

**What just happened**:
- UI sent `PATCH /api/suppliers/4` with the new rate
- API validated and stored it
- Database recorded the timestamp automatically
- UI reloaded the supplier list
- You see the updated rate and timestamp

---

## 📊 Dashboard Overview

The dashboard shows four quick stats:

| Stat | Meaning | Your Data |
|------|---------|-----------|
| **Total Suppliers** | All suppliers in the system | 15 |
| **Active** | Suppliers with status = "active" | 13 |
| **USA** | Suppliers in United States | 7 |
| **Spain** | Suppliers in Spain | 8 |

---

## 🔍 Common Operations

### View suppliers in one country

1. Click **Country** dropdown
2. Select **USA** or **Spain**
3. Table updates instantly

**Result**: See all suppliers for that country

---

### Find suppliers by service type

1. Click **Category** dropdown
2. Select a service (e.g., "Last Mile Carrier", "Reverse Logistics")
3. Table updates instantly

**Result**: See all suppliers offering that service

**Example**: Select "reverse_logistics" to find return management providers:
- Logística Inversa Iberia (Spain, €6.30/unit)
- ReturnBear (USA, $4.15/unit)

---

### Add a new supplier

1. Click **+ New Supplier**
2. Fill the form:
   - Name: `EcoPack Solutions`
   - Country: `Spain` (auto-sets EUR)
   - Categories: Check `Packaging Materials`
   - Rate: `0.35`
   - Service Zone: `Zaragoza`
   - Contact: `sales@ecopacks.es`
3. Click **Save Supplier**

**Result**: New supplier appears in the list with ID, timestamp, and "Active" status

---

### Update a supplier's rate

**Quick method** (just the rate):
1. Find supplier in table
2. Click **$ Rate** button
3. Enter new rate
4. Done — timestamp auto-recorded

**Full edit** (all details):
1. Find supplier in table
2. Click **✎ Edit** button
3. Update any field
4. Click **Save Supplier**

---

### Suspend a supplier

1. Find supplier in table
2. Click **⊘ Suspend** button
3. Status changes to red "Suspended" badge
4. Data is preserved for audit trails

**To reactivate**: Click the **✓ Activate** button

---

## 🎯 Real-World Scenarios

### Scenario 1: "What carriers do we have in Spain?"

**Solution**:
1. Click Country dropdown → Select **Spain**
2. Result: 6 carriers appear
   - MRW España (€4.90)
   - SEUR (€5.20)
   - DHL Express España (€12.80)
   - Nacex (€4.60)
   - Logística Inversa Iberia (reverse logistics, €6.30)
   - Embalajes Zaragoza (packaging, €0.28)

---

### Scenario 2: "OnTrac just sent us a new rate. Update it."

**Solution**:
1. Find "OnTrac" (or filter USA, then look for it)
2. Click **$ Rate** button
3. Enter `5.95`
4. Done! Timestamp shows Dec 11, 17:30

**Audit trail**: Anyone can see rate was updated today at 17:30 (evidence for cost reviews)

---

### Scenario 3: "SAP WM Cloud isn't working. Mark it as suspended."

**Solution**:
1. Find "SAP WM Cloud" (or filter USA, then look)
2. Click **⊘ Suspend** button
3. Status changes to "Suspended" (red badge)
4. Record is kept for history

**Benefits**: 
- Not deleted (can be reactivated if they fix it)
- Still shows in reports ("We suspended this in Dec due to issues")
- Tracks decision history

---

### Scenario 4: "We're piloting a new packaging vendor in Spain."

**Solution**:
1. Click **+ New Supplier**
2. Enter:
   - Name: `EcoPack Innovations`
   - Country: `Spain` (auto → EUR)
   - Categories: `Packaging Materials`
   - Rate: `0.32`
   - Service Zone: `Zaragoza` (optional)
   - Contact: `contact@ecopacks-innov.es` (optional)
   - Notes: `Pilot Q1 2025, eco-friendly boxes` (optional)
3. Click **Save Supplier**
4. New supplier appears in table with ID #16, timestamp, status "active"

**Later**: If pilot succeeds, rate stays. If not, click **⊘ Suspend** to mark as inactive.

---

## 🧪 Testing the API Directly

If you want to test the API without the UI, use `curl`:

```bash
# List all suppliers
curl http://localhost:8000/api/suppliers

# Get one supplier (ID 1 = UPS Ground)
curl http://localhost:8000/api/suppliers/1

# Filter by country
curl http://localhost:8000/api/suppliers/filter/country?country=Spain

# Filter by category
curl http://localhost:8000/api/suppliers/filter/category?category=carrier_last_mile

# Create a new supplier (make sure it's one line)
curl -X POST http://localhost:8000/api/suppliers \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Supplier","country":"USA","categories":["carrier_last_mile"],"rate_per_shipment":5.0,"currency":"USD"}'

# Update a supplier
curl -X PATCH http://localhost:8000/api/suppliers/1 \
  -H "Content-Type: application/json" \
  -d '{"rate_per_shipment":7.99}'

# Suspend a supplier
curl -X PATCH http://localhost:8000/api/suppliers/5 \
  -H "Content-Type: application/json" \
  -d '{"status":"suspended"}'
```

---

## ✅ Validation — What Won't Work

The system rejects invalid input immediately with clear error messages.

### ❌ Wrong currency for country
```json
{
  "name": "Bad Supplier",
  "country": "USA",
  "currency": "EUR"  ← Wrong! USA must use USD
}
```
**Result**: 422 error "USA suppliers must use USD currency"

---

### ❌ No categories
```json
{
  "name": "Bad Supplier",
  "country": "USA",
  "categories": []  ← Can't be empty!
}
```
**Result**: 422 error "categories must have at least one item"

---

### ❌ Rate is zero or negative
```json
{
  "name": "Bad Supplier",
  "rate_per_shipment": 0  ← Must be > 0
}
```
**Result**: 422 error "Input should be greater than 0"

---

### ❌ Invalid status
```json
{
  "status": "inactive"  ← Only "active" or "suspended" allowed
}
```
**Result**: 422 error "status must be one of ['active', 'suspended']"

**Good news**: The UI prevents most of these by design, but the API will always catch mistakes.

---

## 📂 File Locations

**API**:
- Code: `services/api/`
- Database: `services/api/data/suppliers.json` (auto-created)
- Documentation: `services/api/README.md`

**UI**:
- Code: `uis/application/app/suppliers/`
- Documentation: `uis/application/README.md`

**Project**:
- Full guide: `SUPPLIER_MANAGEMENT_SUMMARY.md`
- Requirements: `SUPPLYBRIEFING.md`

---

## 🆘 Troubleshooting

### "API Connection Failed"

**Problem**: UI shows error "Failed to load suppliers"

**Fix**: 
1. Check API is running: `curl http://localhost:8000/health`
2. If not running, start it in `services/api/`
3. Reload the page

---

### "No suppliers in the list"

**Problem**: Table is empty even though API is running

**Fix**:
1. Check filters are cleared: Click **Clear Filters**
2. If still empty, re-seed the database:
   ```bash
   rm services/api/data/suppliers.json
   # Restart the API - it will re-seed automatically
   ```

---

### "Can't save a supplier"

**Problem**: Form won't submit or shows errors

**Fix**:
1. Check all required fields (*) are filled
2. Check error messages in red
3. Ensure:
   - Rate is > 0
   - Country is "USA" or "Spain"
   - At least one category is checked
   - Email (if provided) looks like an email

---

## 📖 More Information

- **Full API Docs**: `services/api/README.md` — Endpoints, examples, error codes
- **UI Guide**: `uis/application/README.md` — Features, workflows, troubleshooting
- **Business Briefing**: `SUPPLYBRIEFING.md` — Requirements and context
- **Project Summary**: `SUPPLIER_MANAGEMENT_SUMMARY.md` — Architecture and design

---

## 🎓 Learning Resources

### For API developers:

```bash
# Start API with auto-reload (great for development)
python -m uvicorn main:app --reload

# Check API documentation (interactive)
# Open: http://localhost:8000/docs

# See alternative docs
# Open: http://localhost:8000/redoc
```

### For UI developers:

The UI is vanilla JavaScript + HTML + CSS (no framework). To modify:

1. Edit `index.html` for layout and styling
2. Edit `suppliers.js` for API calls and logic
3. Reload the page to see changes

No build step required!

---

## 🚢 Ready to Deploy?

The system is production-ready for internal use. When deploying:

1. Install dependencies: `pip install -r requirements.txt`
2. Set environment variables (see `services/api/main.py`)
3. Start API with a production ASGI server:
   ```bash
   gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
   ```
4. Serve UI from a web server (nginx, Apache, etc.)
5. Update API URL in UI if not `http://localhost:8000`

See `services/api/README.md` for production deployment details.

---

## 📞 Support

**For bugs or questions**:
1. Check this quick start guide
2. Read the full documentation in `services/api/README.md` and `uis/application/README.md`
3. Check the browser console (F12) for detailed errors
4. Review `SUPPLYBRIEFING.md` for business requirements

---

**You're all set! Start by opening the UI and trying one of the common operations above.** 🎉

---

*Built for TrackFlow | Milestone 09: Lightweight Storage API*
