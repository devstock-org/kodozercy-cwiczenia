# K-0003: skill sprawdzający dokumentację

Ćwiczenie do wpisu o skillach Claude Code na blogu Kodożerców. Fikcyjna aplikacja „Lista zadań” ma w dokumentacji
celowo podłożone usterki. Zbudujesz z Claude Code skill, który je znajdzie, i sprawdzisz, kiedy agent go włącza.

- `start/` - aplikacja z dokumentacją, bez skilla. Testy dają `2 passed`.
- `gotowe/` - to samo plus skill `.claude/skills/sprawdz-dokumentacje/` (`SKILL.md` i skrypt), który testowaliśmy.

Listę podłożonych usterek znajdziesz we wpisie. Nie kopiuj jej do projektu, bo agent mógłby ją przeczytać.

## Jak zacząć

```bash
git clone https://github.com/devstock-org/kodozercy-cwiczenia.git
cp -r kodozercy-cwiczenia/K-0003-skill-dokumentacja/start lista-zadan
cd lista-zadan
git init
git add . && git commit -m "Lista zadań"
```

Testy (opcjonalnie, wymagają pytest), w katalogu `lista-zadan`: `python -m pip install pytest`, potem `python -m pytest -q`.

Skrypt z gotowego skilla uruchomisz w katalogu `gotowe`:

```bash
python .claude/skills/sprawdz-dokumentacje/scripts/sprawdz_pliki.py
```

Powinien zgłosić 8 miejsc i zakończyć się kodem wyjścia 1, co oznacza znalezione usterki, a nie awarię.

Więcej ćwiczeń z Claude Code znajdziesz na
[platformie Kodożercy](https://kodozercy.pl/?utm_source=github&utm_campaign=K-0003).
