#!/usr/bin/env bash
# scripts/setup.sh — one-shot dev environment bootstrap
set -euo pipefail

echo "🎬 Clipper — Dev Setup"
echo "======================"

# ── Check prerequisites ──────────────────────────────────────
command -v docker   >/dev/null 2>&1 || { echo "❌ docker not found"; exit 1; }
command -v node     >/dev/null 2>&1 || { echo "❌ node not found"; exit 1; }
command -v python3  >/dev/null 2>&1 || { echo "❌ python3 not found"; exit 1; }

echo "✅ Prerequisites OK"

# ── Environment ──────────────────────────────────────────────
if [ ! -f .env ]; then
  echo "📄 Creating .env from .env.example"
  cp .env.example .env
  echo "⚠️  Update .env with your secrets before running services."
fi

# ── Frontend deps ────────────────────────────────────────────
echo "📦 Installing frontend dependencies…"
cd apps/frontend
npm install
cd ../..

# ── Backend venv ─────────────────────────────────────────────
echo "🐍 Setting up Python virtual environment…"
cd apps/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
pip install -r requirements-dev.txt -q
deactivate
cd ../..

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. docker compose up postgres redis -d    # start infra"
echo "  2. cd apps/backend && source .venv/bin/activate"
echo "  3. alembic upgrade head                   # run migrations"
echo "  4. uvicorn app.main:app --reload           # start API"
echo "  5. cd apps/frontend && npm run dev         # start frontend"
echo ""
echo "  Or: docker compose up --build             # start everything in Docker"
