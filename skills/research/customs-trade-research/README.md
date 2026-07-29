# Customs & trade compliance research (Hermes skill + MCP)

Demo project for **import duty lookup**, **HS code context**, and **sanctions screening** on a country pair (origin → destination). Vocabulary aligns with PST.AG-style trade data services; implementations use **bundled sample JSON** and simulated tools — not live government feeds.

**Repo:** [naufil601/hermes-PST-trade-agent](https://github.com/naufil601/hermes-PST-trade-agent) (branch `customs-trade-research`), nested at `skills/research/customs-trade-research/` inside a Hermes fork.

## Problem this solves

Trade compliance questions need a repeatable workflow: normalize an HS code, try authoritative tariff sources, fall back when services fail, screen parties/routes against sanctions lists, and leave an audit trail. This package gives Hermes (and a standalone runner) that pipeline with explicit recovery when the “live” tariff API is down.

## How it is put together

| Piece | Role |
|-------|------|
| **`SKILL.md`** | Agentic layer — instructions for the model: plan first, tool order, mandatory fallback on live API failure, logging, answer template. |
| **`mcp_server/server.py`** | MCP server `pst-trade-research` exposing the same tools Hermes calls at runtime. |
| **`pst_trade/tools.py`** | Shared implementation: tariff lookup (live + local snapshot), HS description, sanctions screen, JSONL research log. |
| **`agent/run_trade_research.py`** | **Deterministic harness** — fixed plan and tool sequence for demos and CI-style checks **without** a live LLM. |
| **`eval/run_eval.py`** | Runs the harness on fixed cases and asserts expected outcomes (duty found, sanctions flags, live API failure). |
| **`assets/`** | Sample `tariffs.json` and `sanctions.json`. |

**Agent vs harness:** In Hermes chat, the model reads `SKILL.md`, chooses tools via MCP, and handles failures in context. `run_trade_research.py` mirrors that workflow in code so behavior is reproducible; it is not a substitute for evaluating model reasoning traces.

## Setup and run

### Standalone (no Hermes)

From this directory:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python agent/run_trade_research.py --case cn_laptop_de
python eval/run_eval.py
```

Optional: set `OPENAI_API_KEY` or `OPENROUTER_API_KEY` for a natural-language summary at the end of a harness run.

### With Hermes

From the **repository root**:

```bash
./skills/research/customs-trade-research/scripts/install_into_hermes.sh
hermes chat
```

Example prompt:

```text
/customs-trade-research HS 8471.30 from CN to DE
```

MCP config reference: `config/hermes.mcp.example.yaml`.

## Design choices

1. **Live API fails by design** — `lookup_tariff_live_api` returns HTTP 503 so the skill must exercise the local snapshot path (matches real outage handling).
2. **Single tools module** — MCP server and harness import `pst_trade.tools` so MCP and eval stay aligned.
3. **Structured logging** — `log_research_step` appends to `logs/research_trace.jsonl` for observability in agent and harness runs.
4. **Eval targets the pipeline** — `eval/run_eval.py` subprocesses the deterministic runner and checks JSON outcomes; it does **not** score LLM plans or tool-choice quality. A natural next step is running the same cases through `hermes chat` and scoring traces for planning, recovery, and step logging.

## Limitations (explicit)

- Tariff and sanctions data are **samples**, not official WTO, EU TARIC, OFAC, or national lists.
- The live tariff tool **always fails** in this demo; the success path of that tool is not exercised.
- Sanctions screening uses **simple string matching**, not fuzzy entity resolution or ownership graphs.
- Output is **illustrative** — not legal advice or filing-ready compliance.
- The eval harness is a **regression test for the deterministic pipeline**, not agentic evaluation (task completion / efficiency / safety of model reasoning).

## Quick reference

| Command | Purpose |
|---------|---------|
| `python agent/run_trade_research.py --list-cases` | Show built-in cases |
| `python agent/run_trade_research.py --case ru_steel_de` | Run one case |
| `python eval/run_eval.py` | Run all eval questions |
| `./scripts/install_into_hermes.sh` | Wire MCP + skill into `~/.hermes` |

Data: `assets/tariffs.json`, `assets/sanctions.json`. Agent instructions: `SKILL.md`.
