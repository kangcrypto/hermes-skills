#!/usr/bin/env bash
# One-shot gateway latency probe.
# Prints: turn latencies, polling-conflict counts, and every unit that may be
# polling the same Telegram bot token.
# Usage: bash gateway_latency_probe.sh [log_lines]

set -uo pipefail
N="${1:-15}"
LOG="${HERMES_LOG_DIR:-/root/.hermes/logs}/gateway.log"

echo "=== 1. Machine (expected: idle. If busy, look here first) ==="
uptime; free -h | head -2; df -h / | tail -1

echo
echo "=== 2. Turn latency ground truth (time= is seconds, api_calls= is work done) ==="
if [[ -r "$LOG" ]]; then
  grep "response ready:" "$LOG" | tail -"$N"
else
  echo "no readable $LOG"
fi

echo
echo "=== 3. Polling conflict loop (latency ~= count x ~20s) ==="
if [[ -r "$LOG" ]]; then
  total=$(grep -c "polling conflict" "$LOG" || true)
  echo "total conflicts in log: $total"
  echo "-- last 8 conflict/restart events --"
  grep -E "polling conflict|polling restarted" "$LOG" | tail -8
else
  echo "no readable $LOG"
fi

echo
echo "=== 4. Candidate pollers (ONE token == ONE getUpdates consumer) ==="
systemctl --user list-units --all --no-pager 2>/dev/null \
  | grep -iE 'gateway|openclaw|bot' || echo "(no matching user units)"
echo
for u in hermes-gateway openclaw-gateway; do
  systemctl --user is-active "$u" >/dev/null 2>&1 && \
    echo "$u: $(systemctl --user show "$u" -p MainPID -p ActiveEnterTimestamp --value | tr '\n' ' ')"
done

echo
echo "=== 5. Secondary noise (seconds, not minutes — report as minor) ==="
ELOG="${HERMES_LOG_DIR:-/root/.hermes/logs}/errors.log"
if [[ -r "$ELOG" ]]; then
  echo "-- MCP parking --"
  grep -c "failed initial connection" "$ELOG" || true
  echo "-- auxiliary provider unhealthy / 401 --"
  grep -cE "marking .* unhealthy|Error code: 401" "$ELOG" || true
  echo "-- stale session recovery --"
  grep -c "ended in state.db but still live" "$ELOG" || true
fi

echo
echo "NOTE: never echo full bot tokens or gateway auth tokens. Print bot-id prefixes only."