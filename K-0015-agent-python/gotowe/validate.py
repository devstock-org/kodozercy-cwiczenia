"""Niezależne sprawdzenie pliku planu tym samym walidatorem, bez modelu i bez klucza API.

    python validate.py examples/bad-plan.json
    python validate.py wyniki/plan-....json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from planner.tools import Constraints, ToolError, load_tasks, parse_plan_items, validate_plan

ROOT = Path(__file__).resolve().parent


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # polskie znaki w konsoli Windows
    p = argparse.ArgumentParser()
    p.add_argument("plan_file")
    p.add_argument("--tasks", default=str(ROOT / "data" / "tasks.json"))
    a = p.parse_args(argv)
    plan = json.loads(Path(a.plan_file).read_text(encoding="utf-8"))
    c = plan["constraints"]
    constraints = Constraints(date.fromisoformat(c["start"]), c["days"], c["hours_per_day"])
    try:
        result = validate_plan(parse_plan_items(plan), load_tasks(Path(a.tasks)), constraints)
    except ToolError as exc:
        print(f"Błąd: {exc}")
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("PLAN PRZYJĘTY" if result["ok"] else f"PLAN ODRZUCONY: {len(result['errors'])} błędów")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
