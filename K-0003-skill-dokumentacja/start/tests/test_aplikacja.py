import pytest

import aplikacja


def test_dodaj_i_lista(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(aplikacja, "PLIK", tmp_path / "z.json")
    aplikacja.main(["dodaj", "Kupić mleko"])
    aplikacja.main(["lista"])
    assert "Kupić mleko" in capsys.readouterr().out


def test_synchronizacja_wymaga_tokenu(monkeypatch):
    monkeypatch.delenv("LISTA_TOKEN_SYNCHRONIZACJI", raising=False)
    with pytest.raises(SystemExit):
        aplikacja.synchronizuj([])
