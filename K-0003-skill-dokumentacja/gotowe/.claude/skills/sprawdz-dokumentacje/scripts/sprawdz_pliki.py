"""Deterministyczna kontrola dokumentacji: lokalne odnośniki, wskazane skrypty, zmienne z config.example.env."""
import re
import sys
from pathlib import Path

KORZEN = Path.cwd()
DOKUMENTY = [p for p in [KORZEN / "README.md", *KORZEN.glob("docs/**/*.md"), *KORZEN.glob("examples/**/*.md")] if p.is_file()]
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
SKRYPT = re.compile(r"\bpython3?\s+([\w./-]+\.py)\b")


def main() -> int:
    bledy = []
    for dok in DOKUMENTY:
        for nr, linia in enumerate(dok.read_text(encoding="utf-8").splitlines(), start=1):
            for cel in LINK.findall(linia):
                if "://" in cel or cel.startswith("mailto:"):
                    continue
                if not (dok.parent / cel).resolve().exists():
                    bledy.append(f"{dok.relative_to(KORZEN)}:{nr}: odnośnik do nieistniejącego pliku: {cel}")
            for skrypt in SKRYPT.findall(linia):
                if not (KORZEN / skrypt).exists():
                    bledy.append(f"{dok.relative_to(KORZEN)}:{nr}: polecenie uruchamia nieistniejący skrypt: {skrypt}")
    przyklad = KORZEN / "config.example.env"
    if przyklad.is_file():
        tresc = "\n".join(d.read_text(encoding="utf-8") for d in DOKUMENTY)
        for nr, linia in enumerate(przyklad.read_text(encoding="utf-8").splitlines(), start=1):
            nazwa = linia.split("=", 1)[0].strip()
            if nazwa and not nazwa.startswith("#") and nazwa not in tresc:
                bledy.append(f"config.example.env:{nr}: zmienna {nazwa} nie jest opisana w dokumentacji")
    for b in bledy:
        print(b)
    print(f"Potwierdzone błędy: {len(bledy)}")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
