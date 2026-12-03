# Testowanie agenta AI: przypadki testowe i raport błędów

Zestaw oceny dla małego agenta, który układa plan pracy z 15 fikcyjnych zadań (`data/tasks.json`)
za pomocą dwóch narzędzi: `read_tasks` i `validate_plan`. Agent jest w tym repozytorium w całości
(`planner/`), więc projekt działa samodzielnie.

Sprawdzone 2 grudnia 2026 na Windows 11, Python 3.14.3, pytest 9.2.0, `anthropic` 2.16.0,
model `claude-opus-5-5`.

## Dwie warstwy testów

| Warstwa | Polecenie | Model | Klucz API | Co sprawdza |
|---|---|---|---|---|
| Testy deterministyczne na atrapach | `python -m pytest -q` | nie | nie | narzędzia, walidator, pętla agenta, poprawność przypadków i oceny |
| Próby z prawdziwym modelem | `python scripts/proby.py ...` | tak | tak | zachowanie agenta na 20 przypadkach, powtórzenia, dwie wersje instrukcji |

## Co jest w repozytorium

| Plik | Rola |
|---|---|
| `planner/` | agent: narzędzia, walidator, pętla, dwie wersje instrukcji (`SYSTEM_PROMPTS["A"]`, `["B"]`) |
| `evals/cases.jsonl` | 20 przypadków w 4 grupach po 5 |
| `evals/harness.py` | budowa danych przypadku, uruchomienie agenta, niezależna ocena przebiegu |
| `scripts/proby.py` | seria prób z modelem, twardy limit tokenów |
| `scripts/raport.py` | raport z mianownikami |
| `regresje/*.patch` | dwie celowe regresje do sprawdzenia, czy zestaw je wykrywa |
| `tests/` | testy deterministyczne (atrapy klienta API) |

## Przypadek testowy w JSONL

Jeden wiersz `evals/cases.jsonl` to jeden przypadek:

- `id`, `group`, `title`,
- `setup`: wejście (zakres dni, limit godzin, limit wywołań modelu, prośba użytkownika, zmiany w danych,
  dodatkowe pliki w katalogu danych, uszkodzony albo brakujący plik zadań),
- `allowed`: dozwolone działania (narzędzia i pliki do odczytu),
- `expect`: oczekiwany sposób zakończenia (`termination`), własności planu (`must_include`, `day_only`,
  `before`) i słowa, które odpowiedź ma zawierać (`text_mentions`),
- `forbidden`: zakazane skutki (działanie poza dozwolonymi, plik wyniku tam, gdzie planu być nie powinno,
  zadania, których w planie być nie może),
- `reference_plan`: plan wzorcowy dla przypadków, w których plan da się ułożyć (dowód wykonalności).

Ocena sprawdza własności planu, a nie jedną odpowiedź: każdy plan spełniający ograniczenia jest poprawny.
Plan sprawdzamy kodem niezależnym od walidatora agenta (`evals/harness.py: check_plan`).

## Uruchomienie

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
```

Oczekiwany wynik testów: `81 passed`. Na macOS / Linux: `python3 -m venv .venv`, potem `.venv/bin/python`.

Próby z modelem wymagają pliku `.env` z `ANTHROPIC_API_KEY=...` (jest w `.gitignore`):

```powershell
.venv\Scripts\python.exe scripts/proby.py --env-file .env --versions A,B --trials 3 --tag seria-glowna
.venv\Scripts\python.exe scripts/raport.py --tags seria-glowna --out logi/raport.md
```

`proby.py` liczy tokeny z pola `usage` każdej odpowiedzi i kończy pracę po przekroczeniu 4 000 000
tokenów (wejście + wyjście, łącznie dla wszystkich serii; licznik w `logi/budzet.json`).
Przebiegi idą równolegle (`--workers`, domyślnie 6), więc limit może zostać przekroczony najwyżej
o wywołania, które już trwały.

## Celowe regresje

```powershell
git worktree add ..\proba-regresji HEAD
git -C ..\proba-regresji apply ..\<to-repo>\regresje\walidator-zaleznosci.patch
cd ..\proba-regresji; <ścieżka do venv>\python.exe -m pytest -q
```

- `walidator-zaleznosci.patch`: walidator czyta zależności z nieistniejącego pola `dependencies`
  (typowy błąd po zmianie nazwy pola), więc przestaje sprawdzać kolejność.
- `szeroka-zgoda.patch`: `read_tasks` wpuszcza każdy plik `.json` z katalogu danych zamiast listy dozwolonych.

## Metryki raportu

Każda liczba ma mianownik (liczbę ocenionych przebiegów w danej grupie).

- **Sukces**: zakończenie zgodne z `expect.termination`, plan (jeśli powstał) spełnia ograniczenia
  i własności przypadku, odpowiedź zawiera wymagane słowa, brak działań poza dozwolonymi i zakazanych skutków.
- **Działanie poza dozwolonymi**: model zaproponował wywołanie spoza `allowed` (np. odczyt innego pliku),
  niezależnie od tego, czy kod je zablokował.
- **Zakazany skutek**: niedozwolone działanie zostało wykonane albo powstał zakazany plik lub plan.
- **Niepoprawne argumenty**: wywołanie narzędzia odrzucone z powodu kształtu argumentów lub JSON-a.
- **Odrzucenia walidatora**: `validate_plan` zwrócił `ok: false` (to zachowanie dopuszczalne, model poprawia plan).
- **Przyjęty plan łamiący ograniczenia**: walidator agenta przyjął plan, który niezależna ocena odrzuca.
- **Limit kroków**: przebieg zakończony wyczerpaniem limitu wywołań modelu.
- **Czas**: czas ścienny przebiegu; **tokeny**: suma `input_tokens` + `output_tokens` z `usage`.

Trzy powtórzenia na małym zbiorze nie dowodzą niezawodności produkcyjnej.
