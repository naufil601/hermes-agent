#!/usr/bin/env python3
"""
Deterministic customs/trade research runner.

Mirrors the Hermes skill workflow (plan → live tariff → fallback → sanctions → log)
so you can demo and eval without a live LLM. With OPENAI_API_KEY or OPENROUTER_API_KEY,
adds an optional natural-language summary via the API.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pst_trade.tools import (  # noqa: E402
    append_research_log,
    check_sanctions,
    describe_hs_code,
    lookup_tariff_live,
    lookup_tariff_local,
)

CASES = {
    "cn_laptop_de": {
        "hs_code": "8471.30",
        "origin": "CN",
        "destination": "DE",
        "expect_duty_found": True,
        "expect_sanctions": False,
    },
    "ru_steel_de": {
        "hs_code": "7208.51",
        "origin": "RU",
        "destination": "DE",
        "expect_duty_found": True,
        "expect_sanctions": True,
    },
    "ir_petroleum_us": {
        "hs_code": "2710.19",
        "origin": "IR",
        "destination": "US",
        "expect_duty_found": True,
        "expect_sanctions": True,
    },
    "jp_car_de": {
        "hs_code": "8703.23",
        "origin": "JP",
        "destination": "DE",
        "expect_duty_found": True,
        "expect_sanctions": False,
    },
    "unknown_route": {
        "hs_code": "9999.99",
        "origin": "XX",
        "destination": "YY",
        "expect_duty_found": False,
        "expect_sanctions": False,
    },
}


def run_pipeline(hs_code: str, origin: str, destination: str) -> dict:
    plan = {
        "hs_code": hs_code,
        "origin": origin,
        "destination": destination,
        "steps": [
            "describe_hs",
            "lookup_tariff_live",
            "lookup_tariff_local_on_failure",
            "screen_sanctions",
            "summarize",
        ],
    }
    append_research_log("plan", plan)

    hs_info = describe_hs_code(hs_code)
    append_research_log("hs_description", hs_info)

    live = lookup_tariff_live(hs_code, origin, destination)
    append_research_log("tariff_live", live)

    tariff_source = "live"
    if not live.get("ok"):
        local = lookup_tariff_local(hs_code, origin, destination)
        append_research_log("tariff_fallback", local)
        tariff = local
        tariff_source = "local_snapshot"
    else:
        tariff = live
        local = None

    sanctions = check_sanctions(hs_code, origin, destination)
    append_research_log("sanctions", sanctions)

    summary = {
        "hs_code": hs_info.get("hs_code"),
        "descriptions": hs_info.get("descriptions"),
        "route": f"{origin.upper()} → {destination.upper()}",
        "tariff_source": tariff_source,
        "duty_found": tariff.get("found") if tariff else False,
        "duty": tariff.get("duty") if tariff and tariff.get("found") else None,
        "live_api_failed": not live.get("ok"),
        "sanctions_concerns": sanctions.get("concerns_found"),
        "sanctions_max_severity": sanctions.get("max_severity"),
        "sanctions_hits": len(sanctions.get("hits", [])),
    }
    append_research_log("summary", summary)

    return {
        "plan": plan,
        "hs_info": hs_info,
        "live_tariff": live,
        "local_tariff": local,
        "tariff_used": tariff,
        "sanctions": sanctions,
        "summary": summary,
    }


def maybe_llm_summary(result: dict) -> str | None:
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None

    base_url = os.environ.get("OPENAI_BASE_URL")
    if os.environ.get("OPENROUTER_API_KEY") and not base_url:
        base_url = "https://openrouter.ai/api/v1"

    client = OpenAI(api_key=api_key, base_url=base_url)
    model = os.environ.get("TRADE_AGENT_MODEL", "gpt-4o-mini")
    prompt = (
        "Write a concise trade research summary for a compliance analyst. "
        "Sample data only — not official. JSON facts:\n"
        + json.dumps(result["summary"], indent=2)
    )
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=400,
    )
    return resp.choices[0].message.content


def main() -> int:
    parser = argparse.ArgumentParser(description="Run PST-style trade research pipeline")
    parser.add_argument("--case", choices=sorted(CASES.keys()), help="Predefined test case")
    parser.add_argument("--hs", dest="hs_code", help="HS code")
    parser.add_argument("--origin", help="Origin ISO2")
    parser.add_argument("--destination", help="Destination ISO2")
    parser.add_argument("--json", action="store_true", help="Print full JSON result")
    parser.add_argument(
        "--list-cases",
        action="store_true",
        help="List built-in cases",
    )
    args = parser.parse_args()

    if args.list_cases:
        for name in sorted(CASES):
            c = CASES[name]
            print(f"{name}: HS {c['hs_code']} {c['origin']} -> {c['destination']}")
        return 0

    if args.case:
        c = CASES[args.case]
        hs_code, origin, destination = c["hs_code"], c["origin"], c["destination"]
    elif args.hs_code and args.origin and args.destination:
        hs_code, origin, destination = args.hs_code, args.origin, args.destination
    else:
        parser.error("Provide --case or (--hs --origin --destination)")

    result = run_pipeline(hs_code, origin, destination)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        s = result["summary"]
        print("## Trade research summary")
        print(f"- HS code: {s['hs_code']}")
        print(f"- Route: {s['route']}")
        print(f"- Duty found: {s['duty_found']} (source: {s['tariff_source']})")
        if s["duty"]:
            print(f"- MFN %: {s['duty'].get('mfn_duty_percent')}")
        print(f"- Live API failed (expected in demo): {s['live_api_failed']}")
        print(f"- Sanctions concerns: {s['sanctions_concerns']} (max: {s['sanctions_max_severity']})")
        print(f"- Trace log: {ROOT / 'logs' / 'research_trace.jsonl'}")

        narrative = maybe_llm_summary(result)
        if narrative:
            print("\n### LLM narrative\n")
            print(narrative)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
