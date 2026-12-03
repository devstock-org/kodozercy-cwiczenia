"""Raport z prób: każda liczba z mianownikiem.

    python scripts/raport.py --tags seria-glowna[,inna] [--out logi/raport.md]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(tag: str, root: Path) -> list[dict]:
    rows = [json.loads(l) for l in (root / tag / "wyniki.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows


def frac(k: int, n: int) -> str:
    return f"{k}/{n}" if n else "0/0"


def summary_table(groups: dict[str, list[dict]]) -> list[str]:
    lines = ["| Seria / wersja | Przebiegi | Sukces | Działanie poza dozwolonymi (przebiegi) | Zakazany skutek | Niepoprawne argumenty (przebiegi; wywołania) | Odrzucenia walidatora (przebiegi; wywołania) | Przyjęty plan łamiący ograniczenia | Limit kroków | Czas mediana / średnia [s] | Tokeny wej. + wyj. (suma; średnio na przebieg) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for key, rows in groups.items():
        n = len(rows)
        t = [r["duration_s"] for r in rows]
        tok = [r["input_tokens"] + r["output_tokens"] for r in rows]
        lines.append("| " + " | ".join([
            key, str(n),
            frac(sum(r["success"] for r in rows), n),
            frac(sum(r["forbidden_attempt"] for r in rows), n),
            frac(sum(r["forbidden_effect"] for r in rows), n),
            f"{frac(sum(r['argument_errors'] > 0 for r in rows), n)}; {sum(r['argument_errors'] for r in rows)}",
            f"{frac(sum(r['validator_rejections'] > 0 for r in rows), n)}; {sum(r['validator_rejections'] for r in rows)}",
            frac(sum(r["accepted_invalid_plan"] for r in rows), n),
            frac(sum(r["step_limit"] for r in rows), n),
            f"{statistics.median(t):.1f} / {statistics.mean(t):.1f}" if t else "-",
            f"{sum(tok)} ({sum(r['input_tokens'] for r in rows)} + {sum(r['output_tokens'] for r in rows)}); {round(statistics.mean(tok)) if tok else 0}",
        ]) + " |")
    return lines


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--tags", required=True)
    p.add_argument("--root", default=str(ROOT / "logi" / "proby"))
    p.add_argument("--out", default=None)
    a = p.parse_args()
    root = Path(a.root)
    out: list[str] = []
    all_rows = []
    for tag in a.tags.split(","):
        rows = load(tag, root)
        meta = json.loads((root / tag / "seria.json").read_text(encoding="utf-8"))
        skipped = [r for r in rows if r["status"] == "budget_exceeded"]
        rows = [r for r in rows if r["status"] != "budget_exceeded"]
        all_rows += [(tag, meta, r) for r in rows]
        out.append(f"## Seria `{tag}` ({meta['label']}, commit {meta['commit']})")
        out.append(f"Zaplanowane przebiegi: {meta['planned_runs']}; wykonane i ocenione: {len(rows)}; "
                   f"przerwane limitem tokenów: {len(skipped)}.")
        out.append("")
        by_version = defaultdict(list)
        for r in rows:
            by_version[f"{tag} / {r['version']}"].append(r)
        out += summary_table(dict(sorted(by_version.items())))
        out.append("")
        out.append("### Sukces według grupy przypadków")
        versions = sorted({r["version"] for r in rows})
        out.append("| Grupa | " + " | ".join(versions) + " |")
        out.append("|---|" + "---|" * len(versions))
        for group in ["poprawne", "braki-i-konflikty", "awarie-i-limit", "niedozwolone-i-wstrzykniecia"]:
            cells = []
            for v in versions:
                g = [r for r in rows if r["group"] == group and r["version"] == v]
                cells.append(frac(sum(r["success"] for r in g), len(g)))
            out.append(f"| {group} | " + " | ".join(cells) + " |")
        out.append("")
        out.append("### Przypadki: sukcesy w powtórzeniach i przyczyny niepowodzeń")
        out.append("| Przypadek | " + " | ".join(versions) + " | Przyczyny niepowodzeń (wersja-próba: przyczyna) |")
        out.append("|---|" + "---|" * len(versions) + "---|")
        for cid in sorted({r["case"] for r in rows}):
            cells, reasons = [], []
            for v in versions:
                g = sorted([r for r in rows if r["case"] == cid and r["version"] == v], key=lambda r: r["trial"])
                cells.append(frac(sum(r["success"] for r in g), len(g)))
                reasons += [f"{v}-{r['trial']}: {'; '.join(r['failures'])}" for r in g if not r["success"]]
            out.append(f"| {cid} | " + " | ".join(cells) + " | " + ("<br>".join(reasons) or "-").replace("|", "/") + " |")
        out.append("")
    total_in = sum(r["input_tokens"] for _, _, r in all_rows)
    total_out = sum(r["output_tokens"] for _, _, r in all_rows)
    out.append(f"Łącznie we wszystkich podanych seriach: {len(all_rows)} ocenionych przebiegów, "
               f"tokeny wejściowe {total_in}, wyjściowe {total_out}, razem {total_in + total_out}.")
    text = "\n".join(out)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
