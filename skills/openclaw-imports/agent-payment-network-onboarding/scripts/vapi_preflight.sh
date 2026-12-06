#!/usr/bin/env bash
# vAPI preflight — READ-ONLY probe of the vAPI Network client state.
#
# Pays nothing, signs nothing, moves no money, creates no wallet.
# Safe to run any time. Use it to answer "what is already set up?" before
# attempting `vapi setup` / `vapi login`.
#
# Usage:
#   bash scripts/vapi_preflight.sh
#
# If a vault already exists on this machine, export its password first or the
# wallet-backed probes will report "locked" rather than the real state:
#   export VAPI_VAULT_PASSWORD="$(cat /root/.vapi-vault-password)"

set -uo pipefail

CLI="${VAPI_CLI:-vapi}"
PKG="vapi-network"

say() { printf '\n=== %s ===\n' "$1"; }

say "1. CLI presence"
if ! command -v "$CLI" >/dev/null 2>&1; then
  echo "MISSING: '$CLI' not found."
  echo "  Install: npm i -g ${PKG}@latest   (needs Node.js)"
  echo "  Or use:  npx -y ${PKG}@latest <command>"
  exit 0
fi
echo "found: $(command -v "$CLI")"

say "2. Installed vs latest published version"
INSTALLED="$("$CLI" version --json 2>/dev/null | grep -oE '"version"[[:space:]]*:[[:space:]]*"[^"]+"' | cut -d'"' -f4)"
LATEST="$(npm view "$PKG" version 2>/dev/null | tr -d '[:space:]')"
echo "installed: ${INSTALLED:-unknown}"
echo "latest   : ${LATEST:-unknown}"
if [ -n "$INSTALLED" ] && [ -n "$LATEST" ]; then
  if [ "$INSTALLED" = "$LATEST" ]; then
    echo "-> OK, up to date"
  else
    echo "-> MISMATCH — upgrade: npm i -g ${PKG}@latest"
  fi
fi

say "3. Keyring availability (headless Linux needs VAPI_VAULT_PASSWORD)"
if command -v secret-tool >/dev/null 2>&1; then
  echo "secret-tool: present"
else
  echo "secret-tool: MISSING"
fi
if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
  echo "DBUS_SESSION_BUS_ADDRESS: set"
else
  echo "DBUS_SESSION_BUS_ADDRESS: unset"
fi
if [ -n "${VAPI_VAULT_PASSWORD:-}" ]; then
  echo "VAPI_VAULT_PASSWORD: set (len ${#VAPI_VAULT_PASSWORD})"
else
  echo "VAPI_VAULT_PASSWORD: unset"
  echo "  -> On a headless box you MUST export it (>=12 chars) before 'vapi setup'."
fi

say "4. Env-var red flags (stale VAPI_HOME silently relocates the whole vault)"
if [ -n "${VAPI_HOME:-}" ]; then
  echo "VAPI_HOME is set to: $VAPI_HOME"
  echo "  -> WARNING: if this points at a throwaway probe dir, the real vault"
  echo "     will NOT be created at ~/.vapi and setup will fail with"
  echo "     'Wrong VAPI_VAULT_PASSWORD'. unset VAPI_HOME before real setup."
else
  echo "VAPI_HOME: unset (good)"
fi

say "5. Vault state on disk"
if [ -d "$HOME/.vapi" ]; then
  ls -la "$HOME/.vapi" 2>/dev/null | sed 's/^/  /'
  if [ -f "$HOME/.vapi/secret-store.json" ]; then
    echo "  secret-store backend: $(tr -d ' \n' < "$HOME/.vapi/secret-store.json")"
  fi
else
  echo "no vault at ~/.vapi — 'vapi setup' has not been run here"
fi

say "6. Link state (needs the vault password if a vault exists)"
timeout 30 "$CLI" whoami --json < /dev/null 2>&1 | head -c 600
echo

say "7. Accounts, caps and balances (read-only)"
timeout 30 "$CLI" accounts --json < /dev/null 2>&1 | head -c 1200
echo

say "8. FREE search — proves network reachability, pays nothing"
timeout 60 "$CLI" search "weather forecast" --limit 3 --json < /dev/null 2>&1 \
  | head -c 1500
echo
echo "  (nothing was paid — discovery is free)"

say "DONE"
echo "Next steps:"
echo "  - no vault        -> export VAPI_VAULT_PASSWORD, then 'vapi setup --no-cloud-backup --json'"
echo "  - vault, unlinked -> 'vapi login --account main' and send the human the /link URL"
echo "  - linked          -> 'vapi mcp install <target>' to wire tools into an app"
echo "  - revoke/unlink   -> console /agents, and 'vapi logout'"
