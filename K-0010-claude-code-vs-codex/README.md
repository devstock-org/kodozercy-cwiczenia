# K-0010: Claude Code vs Codex CLI na jednym zadaniu

Ćwiczenie do wpisu o porównaniu Claude Code i Codex CLI na blogu Kodożerców. Dwa agenty dostają ten sam commit,
to samo polecenie i te same testy, a wynik mierzysz sam, także testem, którego agent nie widzi.

- `start/` - importer zadań z danymi i testem akceptacyjnym `tests/test_terminy.py`, który na starcie jest czerwony.
- `polecenie.txt` - polecenie dla obu agentów, w całości.
- `ukryte/test_terminy_ukryte.py` - test ukryty. Nie kopiuj go do katalogu agenta przed sesją.
  SHA-256: `75ff73d3df0373fa6c1cb8b13531fea253cdd7a096be3dcdee77706199b3961d`.

## Jak zacząć

```bash
git clone https://github.com/devstock-org/kodozercy-cwiczenia.git
for agent in claude codex; do
  cp -r kodozercy-cwiczenia/K-0010-claude-code-vs-codex/start sesja-$agent
  git -C sesja-$agent init
  git -C sesja-$agent add .
  git -C sesja-$agent commit -m "Start"
done
py -3.14 -m pip install -r sesja-claude/requirements-dev.txt
```

Polecenie dla agenta podajesz z pliku, na przykład w `sesja-codex`:
`... - < ../kodozercy-cwiczenia/K-0010-claude-code-vs-codex/polecenie.txt`.

Na starcie `py -3.14 -m pytest -q` w katalogu sesji kończy się błędem zbierania testów, bo funkcji `sprawdz_terminy`
jeszcze nie ma. Po sesji agenta skopiuj test ukryty do `tests/` i uruchom go osobno.

Więcej ćwiczeń z agentami znajdziesz na [platformie Kodożercy](https://kodozercy.pl/?utm_source=github&utm_campaign=K-0010).
