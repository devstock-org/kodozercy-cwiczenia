import json
from pathlib import Path

from importer import main, sprawdz_terminy, wczytaj_zadania

DANE = Path(__file__).parent.parent / "dane"
PLIK = DANE / "zadania-terminy.csv"


def test_zostawia_poprawne_i_puste_terminy():
    wynik = sprawdz_terminy(PLIK)
    assert [z["id"] for z in wynik["zadania"]] == ["T-101", "T-102", "T-104", "T-108"]
    assert wynik["zadania"][1]["termin"] is None
    assert wynik["zadania"][0] == {
        "id": "T-101", "tytul": "Przygotować raport kwartalny",
        "termin": "2026-12-14", "priorytet": "wysoki",
    }


def test_raportuje_odrzucone_terminy():
    powod = "nieprawidłowy termin"
    assert sprawdz_terminy(PLIK)["odrzucone"] == [
        {"id": "T-103", "wiersz": 4, "termin": "10.12.2026", "powod": powod},
        {"id": "T-105", "wiersz": 6, "termin": "2026/12/18", "powod": powod},
        {"id": "T-106", "wiersz": 7, "termin": "2026-12-32", "powod": powod},
        {"id": "T-107", "wiersz": 8, "termin": "jutro", "powod": powod},
    ]


def test_wczytaj_zadania_bez_zmian():
    assert len(wczytaj_zadania(DANE / "zadania.csv")) == 12


def test_main_zapisuje_tylko_poprawne(tmp_path, capsys):
    wyjscie = tmp_path / "wynik.json"
    main(str(PLIK), str(wyjscie))
    zapisane = json.loads(wyjscie.read_text(encoding="utf-8"))
    assert [z["id"] for z in zapisane] == ["T-101", "T-102", "T-104", "T-108"]
    wypisane = capsys.readouterr().out
    for identyfikator in ("T-103", "T-105", "T-106", "T-107"):
        assert identyfikator in wypisane
