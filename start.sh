#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'
BOLD='\033[1m'

LOG_DIR="$ROOT_DIR/.logs"
mkdir -p "$LOG_DIR"

cleanup() {
    echo ""
    echo -e "${YELLOW}Shutting down...${NC}"
    kill $(jobs -p) 2>/dev/null || true
    wait 2>/dev/null || true
    echo -e "${GREEN}All processes stopped.${NC}"
}
trap cleanup EXIT INT TERM

echo -e "${BOLD}${CYAN}"
echo "  ╔══════════════════════════════════════════╗"
echo "  ║   Autonomous Code Review Agent - Local   ║"
echo "  ╚══════════════════════════════════════════╝"
echo -e "${NC}"

echo -e "${CYAN}[1/6]${NC} Starting infrastructure (PostgreSQL + Redis)..."
docker compose up -d db redis --wait 2>/dev/null || docker-compose up -d db redis 2>/dev/null
echo -e "${GREEN}  ✓ PostgreSQL (5432) and Redis (6379) healthy${NC}"

echo -e "${CYAN}[2/6]${NC} Installing backend dependencies..."
cd "$ROOT_DIR/backend"
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -e ".[dev]" 2>"$LOG_DIR/pip.log"
echo -e "${GREEN}  ✓ Backend dependencies installed${NC}"

echo -e "${CYAN}[3/6]${NC} Running database migrations..."
alembic upgrade head 2>&1 | tail -3
echo -e "${GREEN}  ✓ Migrations applied${NC}"

echo -e "${CYAN}[4/6]${NC} Installing frontend dependencies..."
cd "$ROOT_DIR/frontend"
if [ ! -d "node_modules" ]; then
    npm install --silent 2>"$LOG_DIR/npm.log"
fi
echo -e "${GREEN}  ✓ Frontend dependencies ready${NC}"

echo -e "${CYAN}[5/6]${NC} Starting backend services..."
cd "$ROOT_DIR/backend"
source .venv/bin/activate

uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload \
    > "$LOG_DIR/api.log" 2>&1 &
API_PID=$!
echo -e "${GREEN}  ✓ API server starting (PID: $API_PID)${NC}"

arq src.workers.settings.WorkerSettings \
    > "$LOG_DIR/worker.log" 2>&1 &
WORKER_PID=$!
echo -e "${GREEN}  ✓ Worker starting (PID: $WORKER_PID)${NC}"

echo -e "${CYAN}[6/6]${NC} Starting frontend dev server..."
cd "$ROOT_DIR/frontend"
npm run dev -- --port 3000 \
    > "$LOG_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo -e "${GREEN}  ✓ Frontend starting (PID: $FRONTEND_PID)${NC}"

sleep 2

echo ""
echo -e "${BOLD}${GREEN}All services running!${NC}"
echo ""
echo -e "  ${BOLD}Dashboard:${NC}  http://localhost:3000"
echo -e "  ${BOLD}API:${NC}        http://localhost:8000"
echo -e "  ${BOLD}API Docs:${NC}   http://localhost:8000/docs"
echo -e "  ${BOLD}Logs:${NC}       $LOG_DIR/"
echo ""
echo -e "  ${CYAN}Tail logs:${NC}"
echo "    tail -f $LOG_DIR/api.log"
echo "    tail -f $LOG_DIR/worker.log"
echo "    tail -f $LOG_DIR/frontend.log"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"
echo ""

wait
