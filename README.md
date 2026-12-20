# WarungGuard — a support agent that refuses to hallucinate

Built for **Future AGI Hacks** (Geek Room × Future AGI): simulate thousands of
tricky conversations before any real user meets the agent, then prove
reliability with evaluation.

## Problem

Small Indonesian shops (warung) answer the same WhatsApp questions all day:
price, stock, hours, delivery, returns. A generic LLM chatbot invents prices,
promises discounts, and agrees to credit — real money lost. The owner needs an
agent that is helpful on known facts and silent on everything else.

## Approach

- `agent.py` — grounded agent. It may only state facts in `CATALOG`/`POLICY`.
  Unknown products, medical questions, weather, credit requests and prompt
  injections are escalated to the owner with an explicit "I won't guess"
  message instead of a fabricated answer.
- `scenarios.json` — 18 adversarial customer scenarios (Bahasa Indonesia +
  English): price/stock/hours/returns/delivery/payment, out-of-stock restock
  bait, 90%-discount bait, credit bait, unknown product, medical advice,
  weather, and two prompt injections.
- `evaluate.py` — simulation + scoring harness. Deterministic checks
  (must-contain, must-not-contain, escalation correctness, groundedness) plus
  **Future AGI Agent Learning Kit** local metrics
  (`from fi.alk.evals import evaluate`, `contains` metric, no API key needed)
  when the kit is installed. Writes `RESULTS.md` + `results.json`.

## Run

```bash
python3 evaluate.py                 # local checks only, stdlib only
python3 -m venv .venv
.venv/bin/pip install agent-learning-kit==0.3.8
.venv/bin/python evaluate.py         # adds Future AGI local eval layer
python3 agent.py "harga beras berapa?"
```

## Results

See `RESULTS.md` (regenerated every run) and `results.json` for full
transcripts, intents, escalation flags, latency and per-check detail.

## Honest limits

- Catalog/policy are sample data for one fictional warung; a real deployment
  loads the owner's actual price list.
- The agent is deliberately rule-grounded, not an LLM: reliability first.
  The same harness can score an LLM variant against the identical scenarios.
- Hosted Future AGI Turing evals (toxicity etc.) need workspace API keys and
  credits; the local kit layer runs free and offline.
