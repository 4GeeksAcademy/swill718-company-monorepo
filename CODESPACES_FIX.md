# TrackFlow Supplier Management System - Codespaces Connection Fix

## Issue
You're seeing: `Failed to load suppliers - Error: Failed to fetch`

This happens when accessing the UI from a Codespace domain like `special-space-lamp-96jw6ggp6v5pf765g-3000.app.github.dev` because the browser can't reach the API on a different port within that domain.

## Solution Applied ✅

The UI code has been updated to automatically detect your environment and construct the correct API endpoint:

### For Codespaces:
- Detects the domain pattern `app.github.dev`
- Converts the port in the hostname from 3000 → 8000
- Example: `special-space-lamp-96jw6ggp6v5pf765g-3000.app.github.dev` → `special-space-lamp-96jw6ggp6v5pf765g-8000.app.github.dev`

### For Localhost:
- Uses port 8000 directly
- Example: `localhost:3000` → `localhost:8000`

## Files Updated

**[suppliers.js](/workspaces/swill718-company-monorepo/uis/application/app/suppliers/suppliers.js)**
- Added `getAPIUrl()` function that auto-detects environment
- Updated error messages to be more helpful
- Added debug logging to console

**[test-connection.html](/workspaces/swill718-company-monorepo/uis/application/app/suppliers/test-connection.html)** (new)
- Diagnostic page to verify your connection setup
- Shows detected environment (Codespaces, localhost, etc.)
- Tests API health and supplier loading
- Access at: `http://localhost:3000/test-connection.html`

## Testing Your Connection

### Option 1: Visit the Test Page
```
http://special-space-lamp-96jw6ggp6v5pf765g-3000.app.github.dev/test-connection.html
```
This shows:
- Your detected environment
- The calculated API endpoint
- Real-time connection test results

### Option 2: Check Browser Console
Open your browser's Developer Tools (F12) → Console tab
- You'll see the calculated API_URL
- Any connection errors will be logged
- Useful for debugging if issues persist

### Option 3: Test API Directly
```bash
# From terminal, test the API
curl http://localhost:8000/api/suppliers | head -50
```

## Expected Result

✅ You should see the supplier dashboard loading with:
- 16 suppliers pre-loaded
- Real-time statistics
- Filtering working by country and category

## If Still Having Issues

1. **Clear browser cache** (Ctrl+Shift+Delete)
2. **Hard refresh** (Ctrl+F5)
3. **Check both servers are running:**
   ```bash
   bash /workspaces/swill718-company-monorepo/check-system.sh
   ```
4. **Visit the test page** for detailed diagnostics

## Technical Details

**Why this happens:**
- Codespaces creates separate preview URLs for each port
- Port 3000: `special-space-lamp-96jw6ggp6v5pf765g-3000.app.github.dev`
- Port 8000: `special-space-lamp-96jw6ggp6v5pf765g-8000.app.github.dev`
- Browser's same-origin policy prevents cross-domain requests
- Solution: Construct the correct domain from the current hostname

**How it works:**
1. Code detects current hostname
2. If it contains `app.github.dev`, replace `-3000.` with `-8000.`
3. If it's `localhost`, use `localhost:8000`
4. Build full API URL with correct protocol (http/https)

## Success Indicators

- ✅ Dashboard loads without errors
- ✅ See all 16 suppliers displayed
- ✅ Filtering by country works
- ✅ Filtering by category works
- ✅ Can update rates and see timestamps update
- ✅ Browser console shows no fetch errors

---

**All systems are running. The UI has been updated to handle Codespaces environments correctly.**
