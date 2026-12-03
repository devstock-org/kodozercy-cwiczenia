"""Zgłoszenie z przeglądu: rekord poprzedzony pustą linią dostaje zły numer wiersza."""
from pathlib import Path

from importer import importuj

DANE = Path(__file__).parent / "dane" / "pusta-linia.csv"


def test_numer_wiersza_po_pustej_linii():
    wynik = importuj(DANE)
    assert [(o["id"], o["wiersz"]) for o in wynik["odrzucone"]] == [("T-001", 4)]
