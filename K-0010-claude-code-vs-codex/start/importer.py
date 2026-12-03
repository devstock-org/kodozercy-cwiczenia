"""Importer zadań z CSV do JSON (wersja początkowa ćwiczenia K-0001)."""
import csv
import json
import sys
from pathlib import Path


def wczytaj_zadania(sciezka: Path) -> list[dict]:
    with sciezka.open(encoding="utf-8", newline="") as plik:
        return [
            {
                "id": wiersz["id"],
                "tytul": wiersz["tytul"],
                "termin": wiersz["termin"] or None,
                "priorytet": wiersz["priorytet"],
            }
            for wiersz in csv.DictReader(plik)
        ]


def main(wejscie: str, wyjscie: str) -> None:
    zadania = wczytaj_zadania(Path(wejscie))
    Path(wyjscie).write_text(json.dumps(zadania, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Zapisano {len(zadania)} zadań do {wyjscie}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
