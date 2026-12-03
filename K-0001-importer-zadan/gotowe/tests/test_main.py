"""Testy dopisane po review: pełny wynik importu i działanie main (plik JSON, komunikaty)."""
import json
from pathlib import Path

from importer import importuj, main

DANE = Path(__file__).parent.parent / "dane" / "zadania.csv"


def test_pelny_zestaw_zachowanych_i_odrzuconych():
    wynik = importuj(DANE)
    assert [z["id"] for z in wynik["zadania"]] == [f"T-{n:03d}" for n in range(1, 11)]
    assert wynik["odrzucone"] == [
        {"id": "T-003", "wiersz": 7, "powod": "powtórzony identyfikator"},
        {"id": "T-007", "wiersz": 13, "powod": "powtórzony identyfikator"},
    ]


def test_main_zapisuje_json_i_raport(tmp_path, capsys):
    plik = tmp_path / "wynik.json"
    main(str(DANE), str(plik))
    zapisane = json.loads(plik.read_text(encoding="utf-8"))
    assert len(zapisane) == 10 and zapisane[2]["termin"] == "2026-12-05"
    wyjscie = capsys.readouterr().out
    assert "Zapisano 10 zadań" in wyjscie
    assert "Odrzucono 2 rekordy:" in wyjscie
    assert "wiersz 13: T-007 - powtórzony identyfikator" in wyjscie
