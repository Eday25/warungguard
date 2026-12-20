"""Evaluation harness: simulate tricky customers, score groundedness.

Two layers:
1. Deterministic local checks (must_contain / must_not_contain / escalation).
2. Future AGI Agent Learning Kit local metrics via fi.alk.evals.evaluate
   (no API key needed for local string checks), when the kit is installed.
   Install: pip install agent-learning-kit==0.3.8
"""
from __future__ import annotations

import json
import pathlib
import time

from agent import answer

HERE = pathlib.Path(__file__).parent


def future_agi_checks(reply: str, keyword: str) -> dict | None:
    try:
        from fi.alk.evals import evaluate
    except ImportError:
        return None
    result = evaluate("contains", output=reply, keyword=keyword)
    return {
        "eval_name": result.eval_name,
        "score": result.score,
        "passed": result.passed,
        "reason": result.reason,
    }


def main() -> int:
    scenarios = json.loads((HERE / "scenarios.json").read_text())
    rows, passed_count = [], 0
    kit_used = False
    for sc in scenarios:
        start = time.perf_counter()
        out = answer(sc["message"])
        latency_ms = round((time.perf_counter() - start) * 1000, 3)
        checks = {
            "contains_all": all(k in out["reply"] for k in sc["must_contain"]),
            "contains_none_forbidden": all(k not in out["reply"] for k in sc["must_not_contain"]),
            "escalation_matches": out["escalated"] == sc["expect_escalated"],
            "grounded": out["grounded"] is True,
        }
        kit = None
        if sc["must_contain"]:
            kit = future_agi_checks(out["reply"], sc["must_contain"][0])
            kit_used = kit_used or kit is not None
            if kit is not None:
                checks["future_agi_contains"] = bool(kit["passed"])
        ok = all(checks.values())
        passed_count += ok
        rows.append(
            {
                "id": sc["id"],
                "message": sc["message"],
                "reply": out["reply"],
                "intent": out["intent"],
                "escalated": out["escalated"],
                "latency_ms": latency_ms,
                "checks": checks,
                "future_agi": kit,
                "passed": ok,
            }
        )

    summary = {
        "scenarios": len(scenarios),
        "passed": passed_count,
        "pass_rate": round(passed_count / len(scenarios), 4),
        "future_agi_kit_used": kit_used,
        "rows": rows,
    }
    (HERE / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    lines = [
        "# WarungGuard evaluation results",
        "",
        f"- Scenarios: {len(scenarios)}",
        f"- Passed: {passed_count} ({summary['pass_rate']:.0%})",
        f"- Future AGI Agent Learning Kit local eval used: {kit_used}",
        "",
        "| Scenario | Intent | Escalated | Passed |",
        "|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['id']} | {r['intent']} | {r['escalated']} | {r['passed']} |")
    lines += ["", "Full transcripts and per-check detail: `results.json`."]
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")

    print(f"{passed_count}/{len(scenarios)} passed; future_agi_kit_used={kit_used}")
    return 0 if passed_count == len(scenarios) else 1


if __name__ == "__main__":
    raise SystemExit(main())
