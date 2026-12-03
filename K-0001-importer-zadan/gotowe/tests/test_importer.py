from pathlib import Path

from importer import wczytaj_zadania

DANE = Path(__file__).parent.parent / "dane" / "zadania.csv"


def test_wczytuje_polskie_znaki_i_puste_terminy():
    zadania = wczytaj_zadania(DANE)
    assert any("Łódzkiej" in z["tytul"] for z in zadania)
    assert any(z["termin"] is None for z in zadania)
