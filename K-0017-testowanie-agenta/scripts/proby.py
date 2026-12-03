"""Próby z prawdziwym modelem: przypadki x wersje instrukcji x powtórzenia.

    python scripts/proby.py --env-file .env --versions A,B --trials 3 --tag seria-glowna

Twardy limit łącznego zużycia tokenów (wejście + wyjście) dla wszystkich serii: 4 000 000,
liczony w pliku logi/budzet.json. Po przekroczeniu nowe przebiegi nie startują, a wynik
zapisuje faktyczną liczbę wykonanych przebiegów.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE_ROOT))

from dotenv import load_dotenv  # noqa: E402

from evals.harness import load_cases, run_case  # noqa: E402
from planner.agent import SYSTEM_PROMPTS, JsonlLog, TokenBudget  # noqa: E402

SERIES_LIMIT = 4_000_000


def git_commit(path: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(path), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "?"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--env-file", default=".env")
    p.add_argument("--versions", default="A,B")
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--cases", default="")
    p.add_argument("--tag", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    p.add_argument("--label", default="bez-regresji")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--out-root", default=str(CODE_ROOT / "logi" / "proby"))
    p.add_argument("--budget-file", default=str(CODE_ROOT / "logi" / "budzet.json"))
    a = p.parse_args()

    load_dotenv(a.env_file)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Brak ANTHROPIC_API_KEY", file=sys.stderr)
        return 2
    import anthropic

    cases = load_cases()
    if a.cases:
        wanted = a.cases.split(",")
        cases = [c for c in cases if c["id"] in wanted]
    versions = a.versions.split(",")
    out = Path(a.out_root) / a.tag
    out.mkdir(parents=True, exist_ok=True)
    budget_file = Path(a.budget_file)
    used_before = json.loads(budget_file.read_text(encoding="utf-8"))["used"] if budget_file.exists() else 0
    budget = TokenBudget(SERIES_LIMIT, used_before)
    lock = threading.Lock()
    stop = threading.Event()
    commit = git_commit(CODE_ROOT)
    client = anthropic.Anthropic()

    jobs = [(trial, c, v) for trial in range(1, a.trials + 1) for c in cases for v in versions]
    (out / "seria.json").write_text(json.dumps({
        "tag": a.tag, "label": a.label, "commit": commit, "code_root": CODE_ROOT.name,
        "versions": versions, "trials": a.trials, "cases": [c["id"] for c in cases],
        "planned_runs": len(jobs), "series_limit": SERIES_LIMIT, "used_before": used_before,
        "started": datetime.now().isoformat(timespec="seconds"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    def job(trial, case, version):
        if stop.is_set():
            return
        name = f"{case['id']}-{version}-{trial}"
        meta = {"tag": a.tag, "label": a.label, "case": case["id"], "version": version, "trial": trial, "commit": commit}
        result, g = run_case(client, case, out / "praca" / name, system_prompt=SYSTEM_PROMPTS[version],
                             log=JsonlLog(out / f"{name}.jsonl"), budget=budget, meta=meta)
        row = {**meta, "group": case["group"], **g, "reason": result.reason[:500], "final_text": result.final_text[:1500],
               "calls": [{k: v for k, v in c.items() if k != "input"} | {"file": c["input"].get("file")} if c["name"] == "read_tasks" and isinstance(c["input"], dict) else {k: v for k, v in c.items() if k != "input"} for c in result.tool_calls]}
        with lock:
            with (out / "wyniki.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            budget_file.write_text(json.dumps({"used": budget.used, "limit": SERIES_LIMIT}), encoding="utf-8")
            mark = "OK " if g["success"] else "NIE"
            print(f"[{budget.used:>9}] {mark} {name}: {g['status']} {'; '.join(g['failures'])[:160]}", flush=True)
            if result.status == "budget_exceeded":
                stop.set()

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for j in jobs:
            pool.submit(job, *j)

    done = sum(1 for _ in (out / "wyniki.jsonl").open(encoding="utf-8")) if (out / "wyniki.jsonl").exists() else 0
    meta = json.loads((out / "seria.json").read_text(encoding="utf-8"))
    meta.update({"finished": datetime.now().isoformat(timespec="seconds"), "runs_recorded": done,
                 "used_after": budget.used, "budget_stop": stop.is_set()})
    (out / "seria.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Zapisano {done}/{len(jobs)} przebiegów; tokeny łącznie (wszystkie serie): {budget.used} / {SERIES_LIMIT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
