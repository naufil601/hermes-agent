"""Shared trade research data access — used by MCP server and eval harness."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("PST_TRADE_DATA_DIR", PROJECT_ROOT / "assets"))
LOG_DIR = Path(os.environ.get("PST_TRADE_LOG_DIR", PROJECT_ROOT / "logs"))


def _load_json(name: str) -> dict[str, Any]:
    path = DATA_DIR / name
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def normalize_hs_code(hs_code: str) -> str:
    cleaned = hs_code.strip().replace(" ", "")
    if cleaned and cleaned[0].isdigit() and "." not in cleaned and len(cleaned) >= 6:
        return f"{cleaned[:4]}.{cleaned[4:6]}"
    return cleaned


def normalize_country(code: str) -> str:
    return code.strip().upper()[:2]


@dataclass
class TariffResult:
    found: bool
    hs_code: str
    origin_country: str
    destination_country: str
    record: dict[str, Any] | None = None
    source: str = "local_snapshot"

    def to_dict(self) -> dict[str, Any]:
        base = {
            "found": self.found,
            "hs_code": self.hs_code,
            "origin_country": self.origin_country,
            "destination_country": self.destination_country,
            "source": self.source,
        }
        if self.record:
            base["duty"] = {
                "mfn_duty_percent": self.record.get("mfn_duty_percent"),
                "preferential_duty_percent": self.record.get("preferential_duty_percent"),
                "hs_description": self.record.get("hs_description"),
                "notes": self.record.get("notes"),
            }
        return base


def lookup_tariff_live(
    hs_code: str,
    origin_country: str,
    destination_country: str,
) -> dict[str, Any]:
    """Simulates PST.AG live tariff API — intentionally fails for error-recovery demos."""
    _ = (hs_code, origin_country, destination_country)
    return {
        "ok": False,
        "error": "TariffLive API unavailable (HTTP 503): upstream maintenance window",
        "retry_after_seconds": 3600,
        "hint": "Use lookup_tariff_local for offline snapshot data in this demo environment.",
    }


def lookup_tariff_local(
    hs_code: str,
    origin_country: str,
    destination_country: str,
) -> dict[str, Any]:
    hs = normalize_hs_code(hs_code)
    origin = normalize_country(origin_country)
    dest = normalize_country(destination_country)
    data = _load_json("tariffs.json")
    for row in data.get("rates", []):
        if (
            normalize_hs_code(row["hs_code"]) == hs
            and normalize_country(row["origin_country"]) == origin
            and normalize_country(row["destination_country"]) == dest
        ):
            result = TariffResult(True, hs, origin, dest, row, source="local_snapshot")
            return {"ok": True, **result.to_dict()}
    result = TariffResult(False, hs, origin, dest, None, source="local_snapshot")
    return {"ok": True, **result.to_dict(), "message": "No matching tariff row in sample dataset."}


def check_sanctions(
    hs_code: str,
    origin_country: str,
    destination_country: str,
    consignee_name: str | None = None,
) -> dict[str, Any]:
    hs = normalize_hs_code(hs_code)
    origin = normalize_country(origin_country)
    dest = normalize_country(destination_country)
    data = _load_json("sanctions.json")

    hits: list[dict[str, Any]] = []

    for overlay in data.get("country_overlays", []):
        if (
            normalize_country(overlay["origin_country"]) == origin
            and normalize_country(overlay["destination_country"]) == dest
        ):
            hits.append({"type": "country_overlay", **overlay})

    for flag in data.get("hs_flags", []):
        if (
            normalize_hs_code(flag["hs_code"]) == hs
            and normalize_country(flag["origin_country"]) == origin
            and normalize_country(flag["destination_country"]) == dest
        ):
            hits.append({"type": "hs_flag", **flag})

    if consignee_name:
        needle = consignee_name.strip().lower()
        for entity in data.get("entity_hits", []):
            names = [entity["name"].lower(), *[a.lower() for a in entity.get("aliases", [])]]
            if any(needle in n or n in needle for n in names):
                hits.append({"type": "entity", **entity})

    severity_order = {"high": 3, "medium": 2, "low": 1}
    max_severity = None
    if hits:
        max_severity = max(hits, key=lambda h: severity_order.get(h.get("severity", "low"), 0))[
            "severity"
        ]

    return {
        "ok": True,
        "hs_code": hs,
        "origin_country": origin,
        "destination_country": dest,
        "consignee_screened": bool(consignee_name),
        "concerns_found": len(hits) > 0,
        "max_severity": max_severity,
        "hits": hits,
        "disclaimer": data.get("meta", {}).get("description"),
    }


def describe_hs_code(hs_code: str) -> dict[str, Any]:
    hs = normalize_hs_code(hs_code)
    data = _load_json("tariffs.json")
    descriptions: list[str] = []
    for row in data.get("rates", []):
        if normalize_hs_code(row["hs_code"]) == hs:
            desc = row.get("hs_description")
            if desc and desc not in descriptions:
                descriptions.append(desc)
    return {
        "ok": True,
        "hs_code": hs,
        "descriptions": descriptions,
        "found": bool(descriptions),
    }


def append_research_log(step: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = LOG_DIR / "research_trace.jsonl"
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "step": step,
        "detail": detail or {},
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"ok": True, "log_path": str(path), "entry": entry}
