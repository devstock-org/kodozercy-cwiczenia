"""Test dopisany przy przeglądzie zmiany: polska odmiana w raporcie."""
import pytest

from importer import liczebnik


@pytest.mark.parametrize("n, oczekiwane", [(1, "1 rekord"), (2, "2 rekordy"), (5, "5 rekordów"),
                                           (12, "12 rekordów"), (22, "22 rekordy")])
def test_odmiana_po_liczebniku(n, oczekiwane):
    assert liczebnik(n, "rekord", "rekordy", "rekordów") == oczekiwane
