# Lista zadań

Prosta aplikacja wiersza poleceń do prowadzenia listy zadań w pliku JSON, z synchronizacją z serwerem.

## Wymagania

- Python 3.12 lub nowszy
- Zmienne środowiskowe opisane w [konfiguracji](docs/konfiguracja.md); przykładowe wartości są w `config.example.env`

## Uruchomienie

1. Ustaw zmienne środowiskowe z `config.example.env`.
2. Uruchom aplikację:

```bash
python start.py dodaj "Kupić mleko"
python start.py lista
python start.py synchronizuj
```

Więcej o budowie aplikacji: [architektura](docs/architektura.md). Przykłady poleceń: [examples/polecenia.md](examples/polecenia.md).
