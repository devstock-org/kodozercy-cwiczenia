# K-0015: agent AI w Pythonie

Ćwiczenie do wpisu „Jak stworzyć agenta AI w Pythonie” na blogu Kodożerców. Agent czyta 15 fikcyjnych zadań,
układa plan pracy na pięć dni, sprawdza go własnym walidatorem i zapisuje do pliku.

- `start/` - dane (`data/tasks.json`), celowo błędny plan (`examples/bad-plan.json`), uszkodzony plik do scenariusza
  błędu i `requirements.txt`. Resztę zbudujesz z Claude Code według wpisu.
- `gotowe/` - nasz agent: narzędzia, walidator, pętla, `main.py`, `validate.py` i 31 testów na atrapach (bez klucza API).

## Jak zacząć

```bash
git clone https://github.com/devstock-org/kodozercy-cwiczenia.git
cp -r kodozercy-cwiczenia/K-0015-agent-python/start agent-planujacy
cd agent-planujacy
git init
git add . && git commit -m "Dane i wymagania"
py -3.14 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

Na macOS i Linuksie: `python3 -m venv .venv` i `.venv/bin/python`. Do uruchomienia agenta potrzebny jest klucz API
w pliku `.env` (`ANTHROPIC_API_KEY=...`), który jest w `.gitignore`.

Gotową wersję sprawdzisz bez klucza w katalogu `gotowe`: `python -m pytest -q` (wynik `31 passed`)
i `python validate.py examples/bad-plan.json` (wynik `PLAN ODRZUCONY: 5 błędów`, kod wyjścia 1).

Więcej o budowie agentów znajdziesz na [platformie Kodożercy](https://kodozercy.pl/?utm_source=github&utm_campaign=K-0015).
