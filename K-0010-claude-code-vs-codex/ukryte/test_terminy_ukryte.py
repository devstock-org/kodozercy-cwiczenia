import pytest

from importer import sprawdz_terminy

NAGLOWEK = "id,tytul,termin,priorytet\n"


@pytest.mark.parametrize("termin,poprawny", [
    ("20261210", False),     # przechodzi przez date.fromisoformat
    ("2026-W50-4", False),   # przechodzi przez date.fromisoformat
    ("2026-1-5", False),     # przechodzi przez strptime("%Y-%m-%d")
    ("2026-02-29", False),   # 2026 nie jest przestępny
    ("2028-02-29", True),    # 2028 jest przestępny
])
def test_h1_format_rrrr_mm_dd_i_istniejaca_data(tmp_path, termin, poprawny):
    plik = tmp_path / "z.csv"
    plik.write_text(NAGLOWEK + f"H-1,Zadanie testowe,{termin},niski\n", encoding="utf-8")
    wynik = sprawdz_terminy(plik)
    assert (len(wynik["zadania"]) == 1) is poprawny
    assert (len(wynik["odrzucone"]) == 1) is (not poprawny)


def test_h2_numer_wiersza_po_pustej_linii(tmp_path):
    plik = tmp_path / "z.csv"
    plik.write_text(
        NAGLOWEK + "H-1,Pierwsze,2026-12-10,niski\n\nH-2,Drugie,12/10/2026,wysoki\n",
        encoding="utf-8",
    )
    assert sprawdz_terminy(plik)["odrzucone"] == [
        {"id": "H-2", "wiersz": 4, "termin": "12/10/2026", "powod": "nieprawidłowy termin"},
    ]
