"""Importer zadań z CSV do JSON (wersja początkowa ćwiczenia K-0001)."""
import csv
import json
import sys
from pathlib import Path

POWOD_DUPLIKAT = "powtórzony identyfikator"


def _zadanie(wiersz: dict) -> dict:
    return {
        "id": wiersz["id"],
        "tytul": wiersz["tytul"],
        "termin": wiersz["termin"] or None,
        "priorytet": wiersz["priorytet"],
    }


def wczytaj_zadania(sciezka: Path) -> list[dict]:
    with sciezka.open(encoding="utf-8", newline="") as plik:
        return [_zadanie(wiersz) for wiersz in csv.DictReader(plik)]


class _LinieZNumerami:
    """Iterator linii pliku zapamiętujący, gdzie zaczyna się kolejny rekord CSV.

    Czytnik csv pobiera linie leniwie i pomija puste linie między rekordami,
    więc początek rekordu to pierwsza niepusta linia pobrana od poprzedniego rekordu.
    """

    def __init__(self, plik):
        self._plik = plik
        self.numer = 0
        self.poczatek: int | None = None

    def __iter__(self):
        return self

    def __next__(self) -> str:
        linia = next(self._plik)
        self.numer += 1
        if self.poczatek is None and linia.strip("\r\n"):
            self.poczatek = self.numer
        return linia

    def pobierz_poczatek(self) -> int | None:
        poczatek, self.poczatek = self.poczatek, None
        return poczatek


def importuj(sciezka: Path) -> dict:
    """Wczytuje zadania, odrzucając powtórzone identyfikatory (zostaje pierwsze wystąpienie).

    Numer wiersza w raporcie to numer linii w pliku, w której zaczyna się rekord
    (nagłówek to linia 1).
    """
    zadania: list[dict] = []
    odrzucone: list[dict] = []
    widziane: set[str] = set()
    with Path(sciezka).open(encoding="utf-8", newline="") as plik:
        linie = _LinieZNumerami(plik)
        czytnik = csv.DictReader(linie)
        czytnik.fieldnames  # wczytuje nagłówek
        linie.pobierz_poczatek()
        for wiersz in czytnik:
            poczatek = linie.pobierz_poczatek()
            if wiersz["id"] in widziane:
                odrzucone.append({"id": wiersz["id"], "wiersz": poczatek, "powod": POWOD_DUPLIKAT})
            else:
                widziane.add(wiersz["id"])
                zadania.append(_zadanie(wiersz))
    return {"zadania": zadania, "odrzucone": odrzucone}


def liczebnik(n: int, jeden: str, kilka: str, wiele: str) -> str:
    """Polska odmiana po liczebniku: 1 zadanie, 2 zadania, 5 zadań, 22 zadania, 12 zadań."""
    if n == 1:
        return f"{n} {jeden}"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} {kilka}"
    return f"{n} {wiele}"


def main(wejscie: str, wyjscie: str) -> None:
    wynik = importuj(Path(wejscie))
    zadania, odrzucone = wynik["zadania"], wynik["odrzucone"]
    Path(wyjscie).write_text(json.dumps(zadania, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Zapisano {liczebnik(len(zadania), 'zadanie', 'zadania', 'zadań')} do {wyjscie}")
    if odrzucone:
        print(f"Odrzucono {liczebnik(len(odrzucone), 'rekord', 'rekordy', 'rekordów')}:")
        for o in odrzucone:
            print(f"  wiersz {o['wiersz']}: {o['id']} - {o['powod']}")
    else:
        print("Brak odrzuconych rekordów.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
