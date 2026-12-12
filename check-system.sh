#!/bin/bash
echo "════════════════════════════════════════════════════════════"
echo "    🔍 TrackFlow Supplier Management System Status"
echo "════════════════════════════════════════════════════════════"
echo ""

# Check API
echo "📡 Checking API Server (port 8000)..."
if curl -s http://localhost:8000/health | grep -q "healthy"; then
  echo "   ✅ API is healthy"
  SUPPLIERS=$(curl -s http://localhost:8000/api/suppliers | python -c "import sys, json; print(len(json.load(sys.stdin)))")
  echo "   📦 Suppliers in database: $SUPPLIERS"
else
  echo "   ❌ API is not responding"
fi
echo ""

# Check UI
echo "🌐 Checking Web UI (port 3000)..."
if curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/ | grep -q "200"; then
  echo "   ✅ Web UI is running"
else
  echo "   ❌ Web UI is not responding"
fi
echo ""

# Check Database File
echo "💾 Checking Database File..."
if [ -f "/workspaces/swill718-company-monorepo/services/api/data/suppliers.json" ]; then
  SIZE=$(du -h "/workspaces/swill718-company-monorepo/services/api/data/suppliers.json" | cut -f1)
  echo "   ✅ Database file exists ($SIZE)"
else
  echo "   ⚠️  Database file not found (will be created on first run)"
fi
echo ""

echo "════════════════════════════════════════════════════════════"
echo "🎯 Access URLs:"
echo "   • Dashboard:  http://localhost:3000/"
echo "   • API Docs:   http://localhost:8000/docs"
echo "   • Test Page:  http://localhost:3000/test.html"
echo "════════════════════════════════════════════════════════════"
