# PST Trade Research (Hermes skill + MCP)

Customs and trade compliance demo for Hermes — see full documentation in this directory.

**Location:** `skills/research/customs-trade-research/` inside the [hermes-agent](https://github.com/NousResearch/hermes-agent) repo.

## Quick start

From the **hermes-agent repository root**:

```bash
cd skills/research/customs-trade-research
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python agent/run_trade_research.py --case cn_laptop_de
python eval/run_eval.py
```

## Hermes

```bash
./skills/research/customs-trade-research/scripts/install_into_hermes.sh
hermes chat
/customs-trade-research HS 8471.30 from CN to DE
```

Sample datasets: `assets/tariffs.json`, `assets/sanctions.json`.
