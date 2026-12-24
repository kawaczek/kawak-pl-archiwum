# Archiwum wydarzeń kawak.pl

Publiczna kopia wszystkich wydarzeń z kalendarza Gorzowa Wielkopolskiego
[kawak.pl](https://kawak.pl) — minionych i nadchodzących. Kronika miasta
dla każdego, zabezpieczenie na wypadek, gdyby baza strony zginęła przy
kolejnych przenosinach.

## Zawartość

- **7545 wydarzeń**, zakres dat: 2024-12-01 – 2027-11-21
- Ostatnia aktualizacja: 2026-12-24 10:35:54 (Europe/Warsaw)
- Pliki JSON podzielone na miesiące: `wydarzenia/RRRR/MM.json`,
  np. [wydarzenia/2025/03.json](wydarzenia/2025/03.json) — tylko
  miesiące, w których są wydarzenia.

- **2024** — 273 wydarzeń: [12](wydarzenia/2024/12.json) (273)
- **2025** — 3096 wydarzeń: [01](wydarzenia/2025/01.json) (213), [02](wydarzenia/2025/02.json) (246), [03](wydarzenia/2025/03.json) (325), [04](wydarzenia/2025/04.json) (264), [05](wydarzenia/2025/05.json) (280), [06](wydarzenia/2025/06.json) (350), [07](wydarzenia/2025/07.json) (203), [08](wydarzenia/2025/08.json) (210), [09](wydarzenia/2025/09.json) (264), [10](wydarzenia/2025/10.json) (269), [11](wydarzenia/2025/11.json) (249), [12](wydarzenia/2025/12.json) (223)
- **2026** — 3903 wydarzeń: [01](wydarzenia/2026/01.json) (343), [02](wydarzenia/2026/02.json) (295), [03](wydarzenia/2026/03.json) (392), [04](wydarzenia/2026/04.json) (334), [05](wydarzenia/2026/05.json) (410), [06](wydarzenia/2026/06.json) (445), [07](wydarzenia/2026/07.json) (241), [08](wydarzenia/2026/08.json) (160), [09](wydarzenia/2026/09.json) (306), [10](wydarzenia/2026/10.json) (318), [11](wydarzenia/2026/11.json) (375), [12](wydarzenia/2026/12.json) (284)
- **2027** — 273 wydarzeń: [01](wydarzenia/2027/01.json) (194), [02](wydarzenia/2027/02.json) (36), [03](wydarzenia/2027/03.json) (11), [04](wydarzenia/2027/04.json) (15), [05](wydarzenia/2027/05.json) (8), [06](wydarzenia/2027/06.json) (7), [10](wydarzenia/2027/10.json) (1), [11](wydarzenia/2027/11.json) (1)

- [wydarzenia.csv](wydarzenia.csv) — wszystkie wydarzenia w jednym pliku
  CSV (bez opisów), do arkusza kalkulacyjnego.
- Pliki JSON zawierają pełne pola: tytuł, daty, miejsce, adres, cenę,
  kategorię, opis organizatora, link do biletów/wydarzenia, `poster_url`
  (link do plakatu na kawak.pl; same plakaty nie są w repozytorium)
  oraz `url` — link do strony wydarzenia na kawak.pl
  (`https://kawak.pl/events/<slug>`, jest też kolumną w CSV).

## Aktualizacja

Kopia jest aktualizowana przyrostowo raz w tygodniu: skrypt
[`scripts/eksport.py`](scripts/eksport.py) pobiera z kawak.pl tylko
wydarzenia nowe i zmienione od poprzedniego eksportu, scala je po `id`
i usuwa skasowane w bazie; zmieniają się tylko pliki miesięcy, których
dotyczą zmiany. Pełny eksport od zera: `--pelny`.

## Prawa

Opisy wydarzeń pochodzą od organizatorów i są tu przytoczone 1:1 tak,
jak opublikowano je na kawak.pl. Prawa do opisów i plakatów należą do
ich autorów/organizatorów; kopia służy dokumentowaniu historii wydarzeń
w Gorzowie Wielkopolskim.
