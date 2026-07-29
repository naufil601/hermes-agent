#!/usr/bin/env python3
"""MCP server exposing PST-style customs & trade research tools for Hermes Agent."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure project root is importable when Hermes spawns this script.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mcp.server.fastmcp import FastMCP

from pst_trade.tools import (
    append_research_log,
    check_sanctions,
    describe_hs_code,
    lookup_tariff_live,
    lookup_tariff_local,
)

mcp = FastMCP(
    "pst-trade-research",
    instructions=(
        "Customs and trade compliance research tools for HS codes, import duties, "
        "and sanctions screening. Sample data only — not official tariff or sanctions lists."
    ),
)


@mcp.tool()
def lookup_tariff_live_api(
    hs_code: str,
    origin_country: str,
    destination_country: str,
) -> str:
    """Query the (simulated) live PST tariff service for MFN/preferential duty rates."""
    return json.dumps(
        lookup_tariff_live(hs_code, origin_country, destination_country),
        indent=2,
    )


@mcp.tool()
def lookup_tariff_local_snapshot(
    hs_code: str,
    origin_country: str,
    destination_country: str,
) -> str:
    """Fallback: read import duty from the bundled local JSON tariff snapshot."""
    return json.dumps(
        lookup_tariff_local(hs_code, origin_country, destination_country),
        indent=2,
    )


@mcp.tool()
def screen_sanctions(
    hs_code: str,
    origin_country: str,
    destination_country: str,
    consignee_name: str = "",
) -> str:
    """Screen country-pair and HS-level sanctions flags; optional consignee name match."""
    return json.dumps(
        check_sanctions(
            hs_code,
            origin_country,
            destination_country,
            consignee_name or None,
        ),
        indent=2,
    )


@mcp.tool()
def hs_code_description(hs_code: str) -> str:
    """Return HS code descriptions available in the sample tariff dataset."""
    return json.dumps(describe_hs_code(hs_code), indent=2)


@mcp.tool()
def log_research_step(step: str, detail_json: str = "{}") -> str:
    """Append one JSON line to logs/research_trace.jsonl for observability."""
    try:
        detail = json.loads(detail_json) if detail_json.strip() else {}
    except json.JSONDecodeError as exc:
        return json.dumps({"ok": False, "error": f"detail_json must be valid JSON: {exc}"})
    return json.dumps(append_research_log(step, detail), indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
