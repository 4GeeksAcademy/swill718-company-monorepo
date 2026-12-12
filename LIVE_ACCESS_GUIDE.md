# 🚀 Supplier Management System — LIVE ACCESS GUIDE

**Status: ✅ All Systems Running and Operational**

---

## 🌐 Quick Access

### **Option A: If you're using localhost**
```
Dashboard:        http://localhost:3000/
API Docs:         http://localhost:8000/docs
Connection Test:  http://localhost:3000/test.html
```

### **Option B: If you're in a Codespace with a custom domain**
```
Dashboard:        https://your-codespace-domain-3000.preview.app.github.dev/
API Docs:         https://your-codespace-domain-8000.preview.app.github.dev/docs
Connection Test:  https://your-codespace-domain-3000.preview.app.github.dev/test.html
```

**Don't know your domain?** Open the **Connection Test** page — it will auto-detect everything for you!

---

## ✅ System Status

| Component | Status | Port | Details |
|-----------|--------|------|---------|
| **API Server** | ✅ Running | 8000 | FastAPI + Uvicorn |
| **Web UI** | ✅ Running | 3000 | Vanilla JavaScript |
| **Database** | ✅ Operational | - | TinyDB (16 suppliers) |
| **Validation** | ✅ Enforced | - | Pydantic (422 errors) |

---

## 🎯 What You Can Do Right Now

### **1. View All Suppliers**
- Open: **`http://localhost:3000/`**
- See 16 pre-loaded suppliers with rates, categories, and status
- Real-time statistics: Total, Active, USA/Spain counts

### **2. Filter & Search**
- **By Country**: Select USA (7 suppliers) or Spain (9 suppliers)
- **By Category**: Find carriers, reverse logistics, packaging, etc.
- Results update instantly

### **3. Quick Actions**
- 💵 **$ Rate** — Update supplier rate instantly (auto-timestamp)
- ✎ **Edit** — Modify any supplier details
- ⊘ **Suspend** — Mark as inactive (audit trail preserved)
- ✓ **Activate** — Re-enable suppliers
- ➕ **New** — Create new suppliers with validation

### **4. Test the API**
Open: **`http://localhost:8000/docs`** for interactive API explorer

Or use curl:
```bash
# List all suppliers
curl http://localhost:8000/api/suppliers

# Filter by country
curl http://localhost:8000/api/suppliers/filter/country?country=USA

# Filter by category
curl http://localhost:8000/api/suppliers/filter/category?category=reverse_logistics

# Update a rate
curl -X PATCH http://localhost:8000/api/suppliers/4 \
  -H "Content-Type: application/json" \
  -d '{"rate_per_shipment": 5.95}'
```

---

## 📊 Pre-Loaded Suppliers (16 Total)

### **USA Carriers**
- UPS Ground ($7.45)
- FedEx Ground ($7.90)
- OnTrac ($5.95)
- DHL Express USA ($14.20)
- Laser Ship ($5.80) — Suspended

### **Spain Carriers**
- MRW España (€4.90)
- SEUR (€5.20)
- DHL Express España (€12.80)
- Nacex (€4.60)

### **Reverse Logistics**
- ReturnBear USA ($4.15)
- Logística Inversa Iberia (€6.30)

### **Packaging & Supplies**
- PackSource LA ($0.42)
- Embalajes Zaragoza (€0.28)

### **Facilities & Software**
- CleanTeam West ($1,800/month)
- SAP WM Cloud ($2,200/month) — Suspended
- EcoPack Solutions (€0.35) — Suspended (test)

---

## 🔐 Validation (All Enforced)

The API validates every request and returns HTTP **422** if invalid:

✅ **Country-Currency Match**
- USA → USD only
- Spain → EUR only

✅ **Categories Required**
- At least 1 category must be selected

✅ **Rate Requirements**
- Must be > 0
- Zero/negative rejected

✅ **Status Validation**
- Only "active" or "suspended" allowed

✅ **Country Validation**
- Only "USA" or "Spain" allowed

---

## 🧪 Example: Update a Supplier Rate

### Via Web UI (Easiest)
1. Go to `http://localhost:3000/`
2. Find "OnTrac" in the table
3. Click **$ Rate**
4. Enter `5.95`
5. ✅ Done! Timestamp auto-recorded

### Via API
```bash
curl -X PATCH http://localhost:8000/api/suppliers/4 \
  -H "Content-Type: application/json" \
  -d '{"rate_per_shipment": 5.95}'
```

**Result**: HTTP 200, supplier returned with new timestamp

---

## 📂 API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| **GET** | `/api/suppliers` | List all suppliers |
| **GET** | `/api/suppliers/{id}` | Get one supplier |
| **GET** | `/api/suppliers/filter/country?country=USA` | Filter by country |
| **GET** | `/api/suppliers/filter/category?category=carrier_last_mile` | Filter by category |
| **POST** | `/api/suppliers` | Create new supplier |
| **PATCH** | `/api/suppliers/{id}` | Update supplier (auto-timestamps) |
| **DELETE** | `/api/suppliers/{id}` | Remove supplier |

---

## 🔄 How to Restart (if needed)

### **API Server**
```bash
cd services/api
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### **Web UI Server**
```bash
cd uis/application/app/suppliers
python -m http.server 3000 --bind 0.0.0.0
```

### **Check Status**
```bash
bash check-system.sh
```

---

## ⚠️ Troubleshooting

### **"Failed to load suppliers" Error**
- **Cause**: Browser can't reach API
- **Fix**: Check if API is running on port 8000
- **Restart**: Run the API command above

### **"Connection refused"**
- **Cause**: Using wrong hostname for Codespace
- **Fix**: Open the **Connection Test** page → it auto-detects the correct URL
- **Test Page**: `http://localhost:3000/test.html`

### **No Data in Table**
- **Fix 1**: Clear browser cache (Ctrl+Shift+Delete)
- **Fix 2**: Reload page (F5 or Cmd+R)
- **Fix 3**: Check browser console (F12) for errors
- **Fix 4**: If DB is empty, restart API (auto-seeds 16 suppliers)

### **"Address already in use" Error**
- **Cause**: Port already occupied
- **Fix**: Kill the old process
  ```bash
  ps aux | grep http.server
  kill -9 <PID>
  ```

---

## 📖 Full Documentation

For detailed information:

| Document | Purpose |
|----------|---------|
| [SUPPLIER_QUICK_START.md](SUPPLIER_QUICK_START.md) | 5-minute quick start guide |
| [services/api/README.md](services/api/README.md) | API documentation & examples |
| [uis/application/README.md](uis/application/README.md) | UI guide & workflows |
| [SUPPLIER_MANAGEMENT_SUMMARY.md](SUPPLIER_MANAGEMENT_SUMMARY.md) | Full architecture & design |
| [SYSTEM_STATUS.md](SYSTEM_STATUS.md) | Current system status |

---

## 🎓 Learning Path

1. **First 5 mins**: Open dashboard → explore pre-loaded data
2. **Next 10 mins**: Try filtering by country and category
3. **Next 10 mins**: Update a supplier rate and see timestamp
4. **Next 10 mins**: Create a new supplier with form validation
5. **Then**: Read full documentation for advanced workflows

---

## 🚀 You're Ready!

**Everything is running and operational.** No more spreadsheets. No more out-of-sync data.

Just **one centralized supplier database** accessible by everyone.

→ **Open `http://localhost:3000/` now!**

---

*Built for TrackFlow | Centralized Supplier Management System | Real-time • Validated • Audited*
