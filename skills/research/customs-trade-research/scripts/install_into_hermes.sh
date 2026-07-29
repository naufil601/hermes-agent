#!/usr/bin/env bash
# Register the PST trade research MCP server in ~/.hermes/config.yaml
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HERMES_CONFIG="${HERMES_CONFIG:-$HOME/.hermes/config.yaml}"
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
else
  PYTHON="${PYTHON:-python3}"
fi

echo "PST trade example root: $ROOT"

mkdir -p "$HOME/.hermes" "$(dirname "$HERMES_CONFIG")" "$ROOT/logs"

if ! "$PYTHON" -c "import mcp" 2>/dev/null; then
  echo "Installing Python dependencies..."
  "$PYTHON" -m pip install -r "$ROOT/requirements.txt"
fi

MCP_BLOCK=$(cat <<EOF
  pst-trade-research:
    command: $PYTHON
    args:
      - $ROOT/mcp_server/server.py
    env:
      PST_TRADE_DATA_DIR: $ROOT/assets
      PST_TRADE_LOG_DIR: $ROOT/logs
EOF
)

if [[ ! -f "$HERMES_CONFIG" ]]; then
  cat > "$HERMES_CONFIG" <<EOF
mcp_servers:
$MCP_BLOCK
EOF
  echo "Created $HERMES_CONFIG"
else
  if grep -q "pst-trade-research:" "$HERMES_CONFIG" 2>/dev/null; then
    echo "pst-trade-research already present in $HERMES_CONFIG — edit manually if paths changed."
  else
    echo ""
    echo "Add the following under mcp_servers in $HERMES_CONFIG:"
    echo "mcp_servers:"
    echo "$MCP_BLOCK"
  fi
fi

echo ""
echo "Skill: /customs-trade-research (bundled at skills/research/customs-trade-research/)"
echo ""
echo "Next: hermes chat → /customs-trade-research HS 8471.30 CN to DE"
echo "Or:  python agent/run_trade_research.py --case cn_laptop_de  (from $ROOT)"
