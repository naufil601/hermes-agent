---
name: customs-trade-research
description: Use when researching HS import duty and sanctions for a country pair.
version: 1.0.0
author: Hermes Agent Demo
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [customs, trade, hs-code, sanctions, tariff, pst, compliance]
    related_skills: [plan]
---

# Customs & Trade Research (PST.AG-style demo)

## Overview

Structured workflow for answering: **given an HS code and a country pair (origin → destination), what is the applicable import duty and are there sanctions or export-control concerns?**

This skill targets the same vocabulary as [PST.AG](https://www.pst.ag/) data services (HS codes, customs tariffs, sanctions party screening, rules of origin). All numbers and list hits come from **bundled sample JSON** or MCP tools in this repo — not from live government APIs.

## When to Use

- User asks about **import duty**, **MFN/preferential rate**, or **HS classification** for a shipment
- User mentions **sanctions**, **restricted party**, **ECCN**, or **export control** in a trade context
- User invokes `/customs-trade-research` with an HS code and countries

Do **not** use for legal advice, binding compliance decisions, or official filing — always state that outputs are illustrative.

## Prerequisites

1. MCP server **`pst-trade-research`** in `~/.hermes/config.yaml` — run `skills/research/customs-trade-research/scripts/install_into_hermes.sh` from the hermes-agent repo root (see `skills/research/customs-trade-research/config/hermes.mcp.example.yaml`).
2. This skill is bundled at `skills/research/customs-trade-research/` (sync via `hermes update` if missing locally).
3. Optional: set `PST_TRADE_DATA_DIR` / `PST_TRADE_LOG_DIR` (defaults: `assets/` and `logs/` under this skill directory).

## Required behavior (maps to agentic engineering expectations)

### 1. Plan before acting

Before calling tariff or sanctions tools, write a short plan (3–6 bullets) covering:

- Parsed HS code (normalized `####.##` form)
- ISO origin and destination countries
- Tools you will call, in order
- What you will do if the live tariff API fails

You may save the plan under `.hermes/plans/` or log it with `log_research_step(step="plan", ...)`.

### 2. Tool calling sequence

Default pipeline:

1. `hs_code_description` — confirm the HS description when helpful
2. `lookup_tariff_live_api` — **try live service first**
3. On failure → `lookup_tariff_local_snapshot` — **mandatory fallback**
4. `screen_sanctions` — always run for the same triple
5. `log_research_step` — after each major phase (`plan`, `tariff_live`, `tariff_fallback`, `sanctions`, `summary`)

### 3. Error recovery (critical)

`lookup_tariff_live_api` **simulates outage** (HTTP 503). When it returns `"ok": false`:

- Do **not** stop or guess a duty rate
- Log the failure
- Call `lookup_tariff_local_snapshot` with the same parameters
- Mention both paths in the final answer (live unavailable → snapshot used)

If local snapshot has `"found": false`, say so explicitly — do not invent rates.

### 4. Observability

Every run should leave a trail in `logs/research_trace.jsonl` via `log_research_step`. In your final reply, include the log file path.

## Final answer template

Use this structure:

```markdown
## Trade research summary
- **HS code**: …
- **Route**: ORIGIN → DESTINATION
- **Duty**: … (% MFN / preferential) — source: live | local snapshot
- **Sanctions / controls**: none | summary with severity
- **Caveats**: sample data only; verify against official schedules
- **Trace log**: logs/research_trace.jsonl
```

## MCP tool reference

| Tool | Purpose |
|------|---------|
| `lookup_tariff_live_api` | Simulated live tariff API (fails by design in demo) |
| `lookup_tariff_local_snapshot` | Offline JSON duty lookup |
| `screen_sanctions` | Country/HS/entity screening against sample lists |
| `hs_code_description` | HS description from sample tariff rows |
| `log_research_step` | Append JSONL observability entry |

## Example invocations

```bash
/customs-trade-research HS 8471.30 from CN to DE — duty and sanctions?

/customs-trade-research 720851 Russia to Germany steel flat-rolled

/customs-trade-research petroleum HS 2710.19 IR to US
```

## Common pitfalls

1. **Skipping sanctions after tariff lookup** — always screen even when duty is 0%.
2. **Stopping when live API fails** — fallback is required, not optional.
3. **Treating sample data as official** — repeat the disclaimer in every user-facing summary.
4. **Forgetting logs** — reviewers expect a visible reasoning trail.

## Verification checklist

- [ ] Plan logged before tool calls
- [ ] Live tariff attempted; fallback used on failure
- [ ] Sanctions screened for same HS + countries
- [ ] `research_trace.jsonl` updated
- [ ] Final summary uses the template above
