"""Test akceptacyjny napisany przed poprawką: powtórzone identyfikatory."""
from pathlib import Path

from importer import importuj

DANE = Path(__file__).parent.parent / "dane" / "zadania.csv"


def test_odrzuca_powtorzone_identyfikatory_i_zostawia_poprawne():
    wynik = importuj(DANE)
    ids = [z["id"] for z in wynik["zadania"]]
    assert len(ids) == len(set(ids)) == 10
    # pierwsze wystąpienie zostaje, kolejne trafiają do raportu odrzuconych
    assert next(z for z in wynik["zadania"] if z["id"] == "T-003")["termin"] == "2026-12-05"
    odrzucone = {(o["id"], o["wiersz"]) for o in wynik["odrzucone"]}
    assert odrzucone == {("T-003", 7), ("T-007", 13)}
    assert all(o["powod"] == "powtórzony identyfikator" for o in wynik["odrzucone"])
