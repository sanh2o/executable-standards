#!/usr/bin/env bash
# Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.
# Owner-only dashboard on 127.0.0.1:8785 (FrontDoor proxies it at /exec-standards/ for owner devices only).
#   esctl.sh start | stop | restart | status | check
# check = run tests and guards and refresh logs/status.json (what the Progress view shows).
set -euo pipefail

MAIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PID_FILE="$MAIN_DIR/logs/server.pid"
LOG_FILE="$MAIN_DIR/logs/server.log"
PY="$MAIN_DIR/.venv/bin/python"
HOST="127.0.0.1"
PORT="${ES_PORT:-8785}"
mkdir -p "$MAIN_DIR/logs"

is_running() {
  [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE" 2>/dev/null)" 2>/dev/null
}

start_srv() {
  if is_running; then echo "ExecutableStandards dashboard already running (PID $(cat "$PID_FILE")) on http://$HOST:$PORT/"; return 0; fi
  rm -f "$PID_FILE"
  cd "$MAIN_DIR"
  setsid -f bash -c "echo \$\$ > '$PID_FILE'; exec '$PY' -u -m explorer.server --host '$HOST' --port '$PORT' >>'$LOG_FILE' 2>&1"
  for _ in $(seq 1 40); do
    if curl -fsS "http://$HOST:$PORT/api/health" >/dev/null 2>&1; then
      echo "ExecutableStandards dashboard started (PID $(cat "$PID_FILE")) on http://$HOST:$PORT/"
      [ -f "$MAIN_DIR/logs/status.json" ] || (setsid -f bash -c "cd '$MAIN_DIR' && '$PY' scripts/status_snapshot.py >>'$MAIN_DIR/logs/check.log' 2>&1")
      return 0
    fi
    sleep 0.25
  done
  echo "Dashboard did not answer /api/health; see $LOG_FILE" >&2
  return 1
}

stop_srv() {
  if is_running; then
    local pid; pid="$(cat "$PID_FILE")"
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
    rm -f "$PID_FILE"; echo "ExecutableStandards dashboard stopped."
  else
    rm -f "$PID_FILE"; echo "ExecutableStandards dashboard was not running."
  fi
}

status_srv() {
  if is_running; then
    echo "ExecutableStandards dashboard running (PID $(cat "$PID_FILE")) on http://$HOST:$PORT/"
    curl -fsS "http://$HOST:$PORT/api/health" || true; echo
  else
    echo "ExecutableStandards dashboard stopped."; return 1
  fi
}

case "${1:-start}" in
  start|start-server) start_srv ;;
  stop) stop_srv ;;
  restart) stop_srv; start_srv ;;
  status) status_srv ;;
  check) cd "$MAIN_DIR" && "$PY" scripts/status_snapshot.py >/dev/null && echo "checks passed; logs/status.json updated" || { echo "checks FAILED; see logs/status.json" >&2; exit 1; } ;;
  *) echo "Usage: $0 {start|stop|restart|status|check}" >&2; exit 2 ;;
esac
