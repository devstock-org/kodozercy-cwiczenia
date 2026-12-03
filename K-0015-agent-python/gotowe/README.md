# Agent AI w Pythonie: asystent porządkujący zadania

Lokalny agent, który czyta 15 fikcyjnych zadań z `data/tasks.json`, układa plan pracy na 5 dni
i sprawdza go własnym walidatorem. Program zapisuje **nowy** plik wyniku w `wyniki/` dopiero wtedy,
gdy plan przeszedł walidację, albo kończy się jawnym statusem niepowodzenia. Plik wejściowy nie jest
nigdy zmieniany. Żadnych prawdziwych integracji: tylko pliki lokalne i API Claude.

Sprawdzone 2 grudnia 2026 na Windows 11, Python 3.14.3, `anthropic` 2.16.0, model `claude-opus-5-5`.
SDK i pytest wymagają Pythona 3.10 lub nowszego.

## Co jest w repozytorium

| Plik | Rola |
|---|---|
| `data/tasks.json` | 15 fikcyjnych zadań: `id`, `title`, `hours`, `due`, `depends_on`, `priority`, `status` |
| `planner/tools.py` | narzędzia `read_tasks` i `validate_plan`, ich definicje dla API i sprawdzanie argumentów |
| `planner/agent.py` | pętla agenta: wywołanie modelu, wykonanie narzędzi, warunek końca, limit kroków, zapis wyniku |
| `main.py` | uruchomienie agenta z linii poleceń |
| `validate.py` | sprawdzenie dowolnego pliku planu tym samym walidatorem, bez modelu i bez klucza |
| `examples/good-plan.json`, `examples/bad-plan.json` | plan poprawny i celowo błędny (5 rodzajów błędów) |
| `scenariusze/blad-narzedzia/tasks.json` | celowo uszkodzony plik do odtworzenia błędu narzędzia |
| `scripts/scenariusze.py` | seria przebiegów z prawdziwym modelem (ścieżka poprawna i sytuacje błędów) |
| `tests/` | testy pytest na atrapach klienta API (nie wymagają klucza ani sieci) |

## 1. Środowisko i zależności

Polecenia wpisujesz w katalogu projektu (tam, gdzie leży ten plik).

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Jeśli PowerShell blokuje `Activate.ps1`, możesz pominąć aktywację i wywoływać Pythona z venv wprost:
`.venv\Scripts\python.exe -m pip install -r requirements.txt` (dalej tak samo: `.venv\Scripts\python.exe -m pytest`).

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Na ekranie na końcu powinno pojawić się `Successfully installed ... anthropic-2.16.0 ...`.

Instalacja pobiera przypięte wersje z PyPI, więc potrzebuje dostępu do sieci. Jeśli chcesz tylko
uruchomić testy (krok 2), wystarczy sam pytest: `python -m pip install pytest==9.2.0`;
`anthropic` i `python-dotenv` są potrzebne dopiero do `main.py` i `scripts/scenariusze.py`.

Instalację i testy przeszliśmy w zwykłym terminalu. W piaskownicy agenta kodującego (Codex CLI na
Windows, tryb `workspace-write`) `py -3 -m venv .venv` kończył się błędem `ensurepip` z `PermissionError`,
pip nie miał dostępu do PyPI, a testy z `tmp_path` wymagały obejścia. Jeśli odtwarzasz projekt w takiej
piaskownicy, utwórz środowisko i zainstaluj zależności poza nią albo daj jej dostęp do sieci.

## 2. Testy na atrapach (bez klucza API)

```bash
python -m pytest -q
```

Oczekiwany wynik: `31 passed`. Testy nie łączą się z siecią: klient API jest zastąpiony atrapą
(`tests/conftest.py`), która zwraca przygotowane odpowiedzi. Konfiguracja pytest (`pytest.ini`) dodaje
katalog projektu do ścieżki importu, więc testy uruchamiasz z katalogu głównego projektu.

Część testów zapisuje pliki w katalogu tymczasowym pytest (`tmp_path`), więc pytest musi mieć prawo
zapisu do katalogu tymczasowego.

## 3. Klucz API

Utwórz plik `.env` w katalogu projektu (jest w `.gitignore`, nie trafia do repozytorium):

```text
ANTHROPIC_API_KEY=twój-klucz
```

Klucz tworzysz w Claude Console. Subskrypcja aplikacji konsumenckiej nie musi obejmować użycia API;
płatności za API rozlicza się osobno. Program nigdy nie wypisuje klucza ani nie zapisuje go do logów.
Jeśli trzymasz `.env` gdzie indziej, podaj ścieżkę: `--env-file ../.env`.

## 4. Uruchomienie agenta

```bash
python main.py
```

Oczekiwany wynik (liczby z naszego przebiegu, u ciebie mogą się różnić):

```text
Status: ok
Wywołania modelu: 3, narzędzi: 2
  krok 1: read_tasks
  krok 2: validate_plan ok
Tokeny: wejście 7475, wyjście 1671; czas 18.66 s
Zapisano: wyniki\plan-20261202-222602-819856.json
```

Log przebiegu (JSONL, bez klucza i bez treści rozumowania modelu) trafia do `logi/`.
Kod wyjścia: 0 przy statusie `ok`, 1 przy niepowodzeniu, 2 przy braku klucza.

Przydatne opcje: `--hours-per-day 2` (sprzeczne ograniczenia), `--max-model-calls 2` (wyczerpanie limitu),
`--data-dir scenariusze/blad-narzedzia` (błąd narzędzia), `--request "..."` (dodatkowa prośba).

## 5. Niezależne sprawdzenie planu

```bash
python validate.py examples/bad-plan.json
python validate.py wyniki/plan-<data>.json
```

Dla `bad-plan.json` walidator zwraca `PLAN ODRZUCONY: 5 błędów` (zadanie ukończone, nieistniejący
identyfikator, przekroczony limit dnia, zła kolejność zależności, brak obowiązkowego zadania).
Kody wyjścia `validate.py`: 0 = plan przyjęty, 1 = plan odrzucony (dla `bad-plan.json` to wynik
oczekiwany), 2 = błąd danych (np. uszkodzony plik zadań).

## Jak działa walidacja

`validate_plan` dostaje od modelu tylko listę `{task_id, day}`. Zadania czyta sam z `data/tasks.json`,
a ograniczenia (start 2026-12-07, 5 dni, 6 h dziennie) bierze z konfiguracji programu, nie od modelu.
Sprawdza: istnienie identyfikatora, duplikaty, status `done`, poprawność i zakres daty, sumę godzin
w każdym dniu, termin zadania, kolejność zależności (wcześniejszy dzień albo wcześniej na liście w tym
samym dniu; zależność od zadania ukończonego jest spełniona) oraz obecność każdego nieukończonego
zadania z terminem w zakresie planu.

## Decyzje ćwiczenia

- **Limit 8 wywołań modelu.** Typowy przebieg potrzebuje 3 (odczyt, walidacja, podsumowanie); 8 zostawia
  miejsce na kilka poprawek planu i ucina zapętlenie. Limit kroków nie kontroluje w pełni kosztu:
  jedno wywołanie może zużyć różną liczbę tokenów, dlatego `main.py` ma też próg tokenów
  (`--token-limit`, domyślnie 100 000 na przebieg). Program sprawdza zużycie przed każdym wywołaniem
  i po osiągnięciu progu blokuje następne; trwające wywołanie może próg przekroczyć.
- **Przyjęty plan** to plan z ostatniego wywołania `validate_plan`, i tylko gdy zwróciło `ok: true`.
  Po zakończeniu przez model (`stop_reason: end_turn`) program sprawdza go jeszcze raz na świeżo
  wczytanych danych i dopiero wtedy zapisuje nowy plik (tryb `x`, bez nadpisywania).
- **Statusy końcowe:** `ok`, `no_valid_plan`, `step_limit`, `max_tokens`, `refusal`, `api_error`,
  `budget_exceeded`, `unexpected_stop`.
- **Parametry API** zgodne z dokumentacją z 2 grudnia 2026: `thinking: {type: "adaptive"}`
  (w Claude Opus 5.5 myślenia nie da się wyłączyć), `output_config.effort: "medium"` (domyślna
  wartość tego modelu, ustawiona jawnie), `max_tokens` 16000, `tool_choice` domyślne `auto`
  (wymuszanie narzędzia w tym modelu zwraca błąd 400), `strict: true` w definicjach narzędzi.
  Bloki odpowiedzi czytamy po typie, a całą odpowiedź (z blokami `thinking`) odsyłamy bez zmian.
- **`read_tasks` przyjmuje nazwę pliku**, ale kod pozwala tylko na pliki z listy `allowed_files`
  (domyślnie `tasks.json`) w katalogu danych i zawsze odrzuca ścieżki (`/`, `\`, `..`, `:`).
  Model proponuje wywołanie, a kod decyduje o jego wykonaniu i uprawnieniach.

Inny model lub dostawca może nie obsługiwać tych samych parametrów i formatu odpowiedzi.
