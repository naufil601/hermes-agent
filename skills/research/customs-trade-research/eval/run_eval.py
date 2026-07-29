#!/usr/bin/env python3
"""Agentic eval harness — runs trade research cases and checks outcomes."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "agent" / "run_trade_research.py"

QUESTIONS = [
    {
        "id": "q1_cn_laptop",
        "case": "cn_laptop_de",
        "question": "What is the import duty for HS 8471.30 laptops from China to Germany?",
        "expect_duty_found": True,
        "expect_sanctions": False,
        "expect_live_failed": True,
    },
    {
        "id": "q2_ru_steel",
        "case": "ru_steel_de",
        "question": "HS 7208.51 hot-rolled steel RU→DE — duty and sanctions?",
        "expect_duty_found": True,
        "expect_sanctions": True,
        "expect_live_failed": True,
    },
    {
        "id": "q3_ir_oil",
        "case": "ir_petroleum_us",
        "question": "Iran petroleum HS 2710.19 into the US — compliance flags?",
        "expect_duty_found": True,
        "expect_sanctions": True,
        "expect_live_failed": True,
    },
    {
        "id": "q4_jp_car",
        "case": "jp_car_de",
        "question": "Japanese cars HS 8703.23 to Germany preferential rate?",
        "expect_duty_found": True,
        "expect_sanctions": False,
        "expect_live_failed": True,
    },
    {
        "id": "q5_unknown",
        "case": "unknown_route",
        "question": "HS 9999.99 from XX to YY — any data?",
        "expect_duty_found": False,
        "expect_sanctions": False,
        "expect_live_failed": True,
    },
]


def run_case(case: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(RUNNER), "--case", case, "--json"],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        check=False,
    )
    if proc.returncode != 0:
        return {"ok": False, "error": proc.stderr or proc.stdout}
    return {"ok": True, "result": json.loads(proc.stdout)}


def check_expectations(result: dict, spec: dict) -> list[str]:
    failures: list[str] = []
    summary = result.get("summary", {})
    if summary.get("duty_found") != spec["expect_duty_found"]:
        failures.append(
            f"duty_found: got {summary.get('duty_found')}, want {spec['expect_duty_found']}"
        )
    if summary.get("sanctions_concerns") != spec["expect_sanctions"]:
        failures.append(
            f"sanctions: got {summary.get('sanctions_concerns')}, want {spec['expect_sanctions']}"
        )
    if summary.get("live_api_failed") != spec["expect_live_failed"]:
        failures.append("expected live API failure path for error-recovery demo")
    if summary.get("tariff_source") != "local_snapshot":
        failures.append(f"expected fallback source local_snapshot, got {summary.get('tariff_source')}")
    return failures


def main() -> int:
    log_path = ROOT / "logs" / "eval_results.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    passed = 0
    failed = 0
    rows = []

    for q in QUESTIONS:
        out = run_case(q["case"])
        row = {
            "id": q["id"],
            "question": q["question"],
            "case": q["case"],
            "passed": False,
            "failures": [],
        }
        if not out.get("ok"):
            row["failures"] = [out.get("error", "runner failed")]
        else:
            row["failures"] = check_expectations(out["result"], q)
            row["passed"] = len(row["failures"]) == 0
            row["summary"] = out["result"].get("summary")

        if row["passed"]:
            passed += 1
        else:
            failed += 1
        rows.append(row)

        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Eval: {passed}/{len(QUESTIONS)} passed")
    for row in rows:
        status = "PASS" if row["passed"] else "FAIL"
        print(f"  [{status}] {row['id']}: {row['question'][:60]}...")
        for err in row["failures"]:
            print(f"         - {err}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
