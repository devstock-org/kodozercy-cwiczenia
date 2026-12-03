# K-0001: importer zadań

Ćwiczenie do wpisu „Claude Code w praktyce: od pustego repozytorium do sprawdzonej zmiany” na blogu Kodożerców.
Importer zamienia plik CSV z zadaniami na JSON i przepuszcza powtórzone identyfikatory. Twoim zadaniem jest
poprawić to z Claude Code i samodzielnie sprawdzić wynik.

- `start/` - wersja początkowa: jeden test przechodzi, a program zapisuje 12 zadań razem z duplikatami.
- `gotowe/` - stan po ćwiczeniu: 10 testów, raport odrzuconych rekordów, poprawna odmiana i numery wierszy.

## Jak zacząć

Skopiuj folder `start` do nowego katalogu i zrób z niego własne repozytorium, żeby agent widział tylko ten projekt:

```bash
git clone https://github.com/devstock-org/kodozercy-cwiczenia.git
cp -r kodozercy-cwiczenia/K-0001-importer-zadan/start importer-zadan
cd importer-zadan
git init
py -3.14 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest -q
.venv/Scripts/python importer.py dane/zadania.csv wynik.json
git add . && git commit -m "Wersja początkowa"
```

Polecenia są dla Git Bash na Windowsie. Na macOS i Linuksie utwórz środowisko poleceniem `python3 -m venv .venv`
i zamień `.venv/Scripts/python` na `.venv/bin/python`.

Powinieneś zobaczyć `1 passed` i `Zapisano 12 zadań do wynik.json`. Testy uruchamiaj w katalogu projektu,
w innym katalogu pojawi się `ModuleNotFoundError: No module named 'importer'`.

Dalsze kroki opisuje wpis. Folder `gotowe` służy do porównania, zajrzyj do niego dopiero po własnej próbie.
Uruchamiasz go tak samo (w katalogu `gotowe`), a wynik to `10 passed`, `Zapisano 10 zadań do wynik.json`
i raport dwóch odrzuconych rekordów z linii 7 i 13.

Więcej ćwiczeń z Claude Code i sprawdzaniem postępu znajdziesz na
[platformie Kodożercy](https://kodozercy.pl/?utm_source=github&utm_campaign=K-0001).
