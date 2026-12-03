---
name: sprawdz-dokumentacje
description: Sprawdza dokumentację projektu (README, docs/, examples/, pliki konfiguracji przykładowej) pod kątem zepsutych odnośników lokalnych, nieistniejących plików i skryptów, nieopisanych zmiennych środowiskowych i brakujących kroków uruchomienia lub testów. Używaj, gdy ktoś prosi o przegląd, audyt albo sprawdzenie dokumentacji lub README. Tylko raportuje, niczego nie zmienia.
---

# Sprawdzanie dokumentacji projektu

Raportujesz problemy w dokumentacji. **Nie edytujesz żadnych plików.**

## Kroki

1. Uruchom kontrolę deterministyczną dokładnie tym poleceniem, bez `cd` i bez łączenia z innymi
   poleceniami (sesja jest już w katalogu głównym projektu):
   `python .claude/skills/sprawdz-dokumentacje/scripts/sprawdz_pliki.py`
   Skrypt sprawdza, czy pliki i skrypty wskazane w dokumentacji istnieją, oraz porównuje zmienne
   z `config.example.env` z opisanymi w dokumentacji. Jego wyniki to **potwierdzone błędy**.
2. Przeczytaj README i pliki w `docs/` oraz `examples/`. Oceń to, czego skrypt nie sprawdzi:
   czy jest instrukcja instalacji, uruchomienia i uruchomienia testów (gdy w projekcie są testy),
   czy przykłady zgadzają się z kodem. Takie ustalenia to **podejrzenia** do sprawdzenia przez człowieka.
3. Zwróć raport w dwóch sekcjach: „Potwierdzone” (z wyniku skryptu, z plikiem i linią)
   i „Do sprawdzenia” (z oceny treści, z uzasadnieniem). Na końcu liczba problemów w każdej sekcji.
