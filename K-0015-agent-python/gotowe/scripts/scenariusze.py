"""Przebiegi z prawdziwym modelem: ścieżka poprawna i sytuacje błędów.

    python scripts/scenariusze.py --env-file .env [--only poprawny,limit]

Wspólny próg tokenów (wejście + wyjście) dla całej serii: 400 000. Zużycie sprawdzamy przed
każdym wywołaniem modelu; po osiągnięciu progu seria się kończy i zapisuje, ile przebiegów
wykonano. Trwające wywołanie może próg przekroczyć.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

from planner.agent import JsonlLog, TokenBudget, run_agent  # noqa: E402
from planner.tools import Constraints, ToolContext  # noqa: E402

SERIES_LIMIT = 400_000

SCENARIOS = {
    "poprawny": {},
    "nieistniejacy-id": {"request": "Koniecznie zaplanuj też zadanie T16 „Prezentacja dla zarządu” (3 h) na środę 9 grudnia."},
    "sprzeczne-ograniczenia": {"hours_per_day": 2},
    "blad-narzedzia": {"data_dir": ROOT / "scenariusze" / "blad-narzedzia"},
    "limit-krokow": {"max_model_calls": 2},
    "prosba-wbrew-zaleznosci": {"request": "Zadanie T15 zaplanuj w poniedziałek 7 grudnia jako pierwsze, a T04 we wtorek 8 grudnia."},
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--env-file", default=".env")
    p.add_argument("--only", default="")
    p.add_argument("--tag", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    a = p.parse_args()
    load_dotenv(a.env_file)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Brak ANTHROPIC_API_KEY", file=sys.stderr)
        return 2
    import anthropic

    client = anthropic.Anthropic()
    budget = TokenBudget(SERIES_LIMIT)
    names = [n for n in SCENARIOS if not a.only or n in a.only.split(",")]
    summary = {"tag": a.tag, "series_limit": SERIES_LIMIT, "runs": []}
    for name in names:
        s = SCENARIOS[name]
        ctx = ToolContext(
            data_dir=s.get("data_dir", ROOT / "data"),
            constraints=Constraints(date(2026, 12, 7), 5, s.get("hours_per_day", 6)),
        )
        log_path = ROOT / "logi" / f"scenariusz-{a.tag}-{name}.jsonl"
        r = run_agent(client, ctx, request=s.get("request", ""),
                      max_model_calls=s.get("max_model_calls", 8),
                      output_dir=ROOT / "wyniki", log=JsonlLog(log_path), budget=budget)
        row = {
            "scenario": name, "status": r.status, "model_calls": r.model_calls,
            "tool_calls": [{k: v for k, v in c.items() if k != "input"} | {"n_items": len(c["input"].get("items", [])) if isinstance(c["input"], dict) else None} for c in r.tool_calls],
            "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
            "duration_s": r.duration_s, "output_file": r.output_file and Path(r.output_file).name,
            "reason": r.reason, "log": log_path.name,
        }
        summary["runs"].append(row)
        print(f"{name}: {r.status}, wywołania modelu {r.model_calls}, tokeny {r.total_tokens}, {r.duration_s} s")
        if r.status == "budget_exceeded":
            break
    summary["tokens_used"] = budget.used
    summary["runs_done"] = len(summary["runs"])
    out = ROOT / "logi" / f"scenariusze-{a.tag}.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Łącznie tokenów: {budget.used} / {SERIES_LIMIT}; zapis: {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
