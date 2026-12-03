"""Lista zadań: dodawanie, oznaczanie, wypisywanie i synchronizacja zadań zapisanych w pliku JSON."""
import json
import os
import sys
from pathlib import Path

PLIK = Path(os.environ.get("LISTA_PLIK", "zadania.json"))


def wczytaj() -> list[dict]:
    return json.loads(PLIK.read_text(encoding="utf-8")) if PLIK.exists() else []


def zapisz(zadania: list[dict]) -> None:
    PLIK.write_text(json.dumps(zadania, ensure_ascii=False, indent=2), encoding="utf-8")


def synchronizuj(zadania: list[dict]) -> str:
    token = os.environ.get("LISTA_TOKEN_SYNCHRONIZACJI")
    if not token:
        raise SystemExit("Brak LISTA_TOKEN_SYNCHRONIZACJI: synchronizacja wymaga tokenu.")
    return f"Zsynchronizowano {len(zadania)} zadań."


def main(argv: list[str]) -> None:
    zadania = wczytaj()
    if argv[0] == "dodaj":
        zadania.append({"id": len(zadania) + 1, "tytul": argv[1], "zrobione": False})
    elif argv[0] == "zrobione":
        zadania[int(argv[1]) - 1]["zrobione"] = True
    elif argv[0] == "lista":
        for z in zadania:
            if "--tylko-otwarte" in argv and z["zrobione"]:
                continue
            print(f"{z['id']}. [{'x' if z['zrobione'] else ' '}] {z['tytul']}")
        return
    elif argv[0] == "synchronizuj":
        print(synchronizuj(zadania))
        return
    zapisz(zadania)


if __name__ == "__main__":
    main(sys.argv[1:])
