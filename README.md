# Archiwum wydarzeń kawak.pl

Publiczna kopia wszystkich wydarzeń z kalendarza Gorzowa Wielkopolskiego
[kawak.pl](https://kawak.pl) — minionych i nadchodzących. Kronika miasta
dla każdego, zabezpieczenie na wypadek, gdyby baza strony zginęła przy
kolejnych przenosinach.

## Zawartość

- **7545 wydarzeń**, zakres dat: 2024-12-01 – 2027-11-21
- Ostatnia aktualizacja: 2026-12-24 10:09:15 (Europe/Warsaw)

- [2024](wydarzenia/2024.json) — 273 wydarzeń
- [2025](wydarzenia/2025.json) — 3096 wydarzeń
- [2026](wydarzenia/2026.json) — 3903 wydarzeń
- [2027](wydarzenia/2027.json) — 273 wydarzeń

- [wydarzenia.csv](wydarzenia.csv) — wszystkie wydarzenia w jednym pliku
  CSV (bez opisów), do arkusza kalkulacyjnego.
- Pliki JSON zawierają pełne pola: tytuł, daty, miejsce, adres, cenę,
  kategorię, opis organizatora, link do biletów/wydarzenia i `poster_url`
  (link do plakatu na kawak.pl; same plakaty nie są w repozytorium).

## Aktualizacja

Kopia jest aktualizowana przyrostowo raz w tygodniu: skrypt
[`scripts/eksport.py`](scripts/eksport.py) pobiera z kawak.pl tylko
wydarzenia nowe i zmienione od poprzedniego eksportu, scala je po `id`
i usuwa skasowane w bazie. Pełny eksport od zera: `--pelny`.

## Prawa

Opisy wydarzeń pochodzą od organizatorów i są tu przytoczone 1:1 tak,
jak opublikowano je na kawak.pl. Prawa do opisów i plakatów należą do
ich autorów/organizatorów; kopia służy dokumentowaniu historii wydarzeń
w Gorzowie Wielkopolskim.
