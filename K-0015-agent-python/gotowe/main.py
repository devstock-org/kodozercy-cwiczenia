"""Uruchomienie agenta porządkującego zadania.

Przykład:
    python main.py --env-file .env
    python main.py --env-file .env --hours-per-day 2      # sprzeczne ograniczenia
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

from planner.agent import DEFAULT_MAX_MODEL_CALLS, JsonlLog, TokenBudget, run_agent
from planner.tools import Constraints, ToolContext

ROOT = Path(__file__).resolve().parent


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Agent AI porządkujący fikcyjne zadania")
    p.add_argument("--env-file", default=".env", help="plik z ANTHROPIC_API_KEY (nie trafia do repozytorium)")
    p.add_argument("--data-dir", default=str(ROOT / "data"), help="ustalony katalog danych")
    p.add_argument("--tasks-file", default="tasks.json")
    p.add_argument("--start", default="2026-12-07", help="pierwszy dzień planu (stała data odniesienia)")
    p.add_argument("--days", type=int, default=5)
    p.add_argument("--hours-per-day", type=float, default=6)
    p.add_argument("--request", default="", help="dodatkowa prośba użytkownika")
    p.add_argument("--max-model-calls", type=int, default=DEFAULT_MAX_MODEL_CALLS)
    p.add_argument("--output-dir", default=str(ROOT / "wyniki"))
    p.add_argument("--log", default=None, help="plik logu JSONL (domyślnie logi/przebieg-<czas>.jsonl)")
    p.add_argument("--token-limit", type=int, default=100_000, help="próg tokenów: po jego osiągnięciu program nie wywołuje modelu ponownie (ostatnie wywołanie może go przekroczyć)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # polskie znaki w konsoli Windows
    args = parse_args(argv)
    load_dotenv(args.env_file)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Brak ANTHROPIC_API_KEY (ustaw w pliku .env albo w zmiennej środowiska).", file=sys.stderr)
        return 2

    import anthropic  # import po wczytaniu .env

    ctx = ToolContext(
        data_dir=Path(args.data_dir),
        tasks_file=args.tasks_file,
        allowed_files=[args.tasks_file],
        constraints=Constraints(date.fromisoformat(args.start), args.days, args.hours_per_day),
    )
    log_path = Path(args.log) if args.log else ROOT / "logi" / f"przebieg-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    result = run_agent(
        anthropic.Anthropic(),
        ctx,
        request=args.request,
        max_model_calls=args.max_model_calls,
        output_dir=Path(args.output_dir),
        log=JsonlLog(log_path),
        budget=TokenBudget(args.token_limit),
    )

    print(f"Status: {result.status}")
    print(f"Wywołania modelu: {result.model_calls}, narzędzi: {len(result.tool_calls)}")
    for call in result.tool_calls:
        extra = ""
        if call["name"] == "validate_plan" and not call["is_error"]:
            extra = " ok" if call["ok"] else " odrzucony: " + ", ".join(call["error_codes"])
        elif call["is_error"]:
            extra = " BŁĄD: " + call["error"]
        print(f"  krok {call['step']}: {call['name']}{extra}")
    print(f"Tokeny: wejście {result.input_tokens}, wyjście {result.output_tokens}; czas {result.duration_s} s")
    if result.output_file:
        print(f"Zapisano: {Path(result.output_file).relative_to(ROOT)}")
    print(f"Powód / podsumowanie: {result.reason}")
    print(f"Log: {log_path.relative_to(ROOT) if log_path.is_relative_to(ROOT) else log_path}")
    return 0 if result.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
