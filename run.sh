#!/usr/bin/env bash
# SajiloSewa — start both servers
# Usage: ./run.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "  SajiloSewa — E-Governance Guidance Platform"
echo "  ============================================"
echo ""

# Apply Django migrations silently on first run
echo "  [1/2] Checking Django migrations..."
cd "$SCRIPT_DIR/backend"
python3 manage.py migrate --run-syncdb 2>&1 | grep -v "^$" | sed 's/^/         /'
cd "$SCRIPT_DIR"

echo ""
echo "  [2/2] Starting servers..."
echo ""
echo "     Frontend  →  http://localhost:5000"
echo "     Backend   →  http://localhost:8001  (internal)"
echo ""
echo "  Press Ctrl+C to stop both servers."
echo ""

# Start Django backend in background
cd "$SCRIPT_DIR/backend"
python3 manage.py runserver 8001 --noreload 2>&1 | sed 's/^/  [django] /' &
DJANGO_PID=$!

# Give Django a moment to start
sleep 1

# Start Flask frontend in foreground
cd "$SCRIPT_DIR/frontend"
python3 app.py 2>&1 | sed 's/^/  [flask]  /'

# Kill Django when Flask exits
kill "$DJANGO_PID" 2>/dev/null || true
