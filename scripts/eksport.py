#!/usr/bin/env python3
"""Eksport wydarzeń kawak.pl do publicznej kopii archiwum.

Struktura: jeden plik JSON na miesiąc, np. wydarzenia/2025/03.json
(tylko miesiące, w których są wydarzenia), plus zbiorczy wydarzenia.csv.

Użycie:
    python3 scripts/eksport.py            # przyrostowo (tylko zmiany)
    python3 scripts/eksport.py --pelny    # pełny eksport od zera

Dane pobiera narzędziem MCP export_events przez lokalnego klienta
konektora kawak (ścieżka w zmiennej KAWAK_MCP_CLIENT albo domyślna
~/workspace/custom-connectors/custom.kawak/bin/client.py).
Sekret MCP zostaje poza repozytorium.
"""

import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
EVENTS_DIR = ROOT / "wydarzenia"
CLIENT = Path(
    os.environ.get(
        "KAWAK_MCP_CLIENT",
        str(Path.home() / "workspace/custom-connectors/custom.kawak/bin/client.py"),
    )
)
WARSAW = ZoneInfo("Europe/Warsaw")
PAGE = 500

CSV_FIELDS = [
    "id", "slug", "url", "title", "dtstart", "dtend", "venue_name", "address",
    "price", "ticket_url", "poster_url", "category_name", "fb_id",
    "status", "series_slug", "series_name", "published_at",
    "created_at", "updated_at",
]

SECRET_PATTERNS = [
    (re.compile(r'\sdata-secret="[^"]*"'), ""),
    (re.compile(r"\sdata-secret='[^']*'"), ""),
    (re.compile(r"([?&])secret=[^\"&\s]+&"), r"\1"),
    (re.compile(r"[?&]secret=[^\"&\s]+"), ""),
]


def clean_event(event):
    # Dokładamy url strony wydarzenia na kawak.pl (pochodna sluga),
    # zaraz za polem slug, żeby był widoczny na początku rekordu.
    slug = event.get("slug")
    url = f"https://kawak.pl/events/{slug}" if slug else None
    rebuilt = {}
    for key, value in event.items():
        if key == "url":
            continue
        rebuilt[key] = value
        if key == "slug":
            rebuilt["url"] = url
    if "url" not in rebuilt:
        rebuilt["url"] = url
    event = rebuilt
    content = event.get("content")
    if isinstance(content, str):
        for pattern, repl in SECRET_PATTERNS:
            content = pattern.sub(repl, content)
        event["content"] = content
    return event


def call_export(offset, since=None):
    args = {"offset": offset, "limit": PAGE}
    if since:
        args["since"] = since
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    ) as fh:
        json.dump(args, fh)
        args_path = fh.name
    try:
        last_error = None
        for attempt in range(3):
            result = subprocess.run(
                [sys.executable, str(CLIENT), "call-tool", "--name",
                 "export_events", "--arguments-file", args_path],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                out = result.stdout
                break
            last_error = result.stderr.strip() or result.stdout.strip()
            print(f"offset {offset}: próba {attempt + 1} nieudana: "
                  f"{last_error[:300]}", file=sys.stderr)
            import time
            time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"export_events offset={offset}: {last_error}")
    finally:
        os.unlink(args_path)
    payload = json.loads(out)
    return json.loads(payload["content"][0]["text"])


def fetch_all(since=None):
    events, deleted, offset = [], [], 0
    while True:
        page = call_export(offset, since=since)
        events.extend(clean_event(e) for e in page.get("events", []))
        deleted = page.get("deleted", deleted)
        offset += page.get("returned", 0)
        if offset >= page.get("total", 0) or page.get("returned", 0) == 0:
            break
    return events, deleted


def month_of(event):
    dtstart = event.get("dtstart") or ""
    if re.match(r"^\d{4}-\d{2}", dtstart):
        return dtstart[:4], dtstart[5:7]
    return "inne", "inne"


def load_existing():
    events = {}
    for path in sorted(EVENTS_DIR.glob("*/*.json")):
        for event in json.loads(path.read_text(encoding="utf-8")):
            events[event["id"]] = event
    return events


def write_all(events):
    events = sorted(events, key=lambda e: (e.get("dtstart") or "", e["id"]))
    by_month = defaultdict(list)
    for event in events:
        by_month[month_of(event)].append(event)

    # Usuń stare pliki: roczne wydarzenia/<rok>.json i nieaktualne miesięczne.
    wanted = {EVENTS_DIR / y / f"{m}.json" for (y, m) in by_month}
    for path in EVENTS_DIR.glob("*.json"):
        path.unlink()
    for path in EVENTS_DIR.glob("*/*.json"):
        if path not in wanted:
            path.unlink()
    for year_dir in EVENTS_DIR.iterdir():
        if year_dir.is_dir() and not any(year_dir.iterdir()):
            year_dir.rmdir()

    for (year, month), month_events in sorted(by_month.items()):
        path = EVENTS_DIR / year / f"{month}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(month_events, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )

    with open(ROOT / "wydarzenia.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(events)

    now = datetime.now(WARSAW).strftime("%Y-%m-%d %H:%M:%S")
    years = Counter(e["dtstart"][:4] for e in events if e.get("dtstart"))
    months = Counter(
        f"{y}-{m}" for (y, m), evs in by_month.items() for _ in evs
    )
    dates = [e["dtstart"][:10] for e in events if e.get("dtstart")]
    meta = {
        "ostatnia_aktualizacja": now,
        "razem": len(events),
        "lata": dict(sorted(years.items())),
        "miesiace": dict(sorted(months.items())),
        "zakres": [min(dates), max(dates)] if dates else [],
        "struktura": "wydarzenia/RRRR/MM.json",
        "zrodlo": "https://kawak.pl",
    }
    (ROOT / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    lines = [
        "# Archiwum wydarzeń kawak.pl",
        "",
        "Publiczna kopia wszystkich wydarzeń z kalendarza Gorzowa Wielkopolskiego",
        "[kawak.pl](https://kawak.pl) — minionych i nadchodzących. Kronika miasta",
        "dla każdego, zabezpieczenie na wypadek, gdyby baza strony zginęła przy",
        "kolejnych przenosinach.",
        "",
        "## Zawartość",
        "",
        f"- **{len(events)} wydarzeń**, zakres dat: "
        f"{meta['zakres'][0]} – {meta['zakres'][1]}",
        f"- Ostatnia aktualizacja: {now} (Europe/Warsaw)",
        "- Pliki JSON podzielone na miesiące: `wydarzenia/RRRR/MM.json`,",
        "  np. [wydarzenia/2025/03.json](wydarzenia/2025/03.json) — tylko",
        "  miesiące, w których są wydarzenia.",
        "",
    ]
    for year in sorted(years):
        month_links = ", ".join(
            f"[{m}](wydarzenia/{year}/{m}.json) ({len(by_month[(year, m)])})"
            for (y, m) in sorted(by_month) if y == year
        )
        lines.append(f"- **{year}** — {years[year]} wydarzeń: {month_links}")
    lines += [
        "",
        "- [wydarzenia.csv](wydarzenia.csv) — wszystkie wydarzenia w jednym pliku",
        "  CSV (bez opisów), do arkusza kalkulacyjnego.",
        "- Pliki JSON zawierają pełne pola: tytuł, daty, miejsce, adres, cenę,",
        "  kategorię, opis organizatora, link do biletów/wydarzenia, `poster_url`",
        "  (link do plakatu na kawak.pl; same plakaty nie są w repozytorium)",
        "  oraz `url` — link do strony wydarzenia na kawak.pl",
        "  (`https://kawak.pl/events/<slug>`, jest też kolumną w CSV).",
        "",
        "## Aktualizacja",
        "",
        "Kopia jest aktualizowana przyrostowo raz w tygodniu: skrypt",
        "[`scripts/eksport.py`](scripts/eksport.py) pobiera z kawak.pl tylko",
        "wydarzenia nowe i zmienione od poprzedniego eksportu, scala je po `id`",
        "i usuwa skasowane w bazie; zmieniają się tylko pliki miesięcy, których",
        "dotyczą zmiany. Pełny eksport od zera: `--pelny`.",
        "",
        "## Prawa",
        "",
        "Opisy wydarzeń pochodzą od organizatorów i są tu przytoczone 1:1 tak,",
        "jak opublikowano je na kawak.pl. Prawa do opisów i plakatów należą do",
        "ich autorów/organizatorów; kopia służy dokumentowaniu historii wydarzeń",
        "w Gorzowie Wielkopolskim.",
        "",
    ]
    (ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    return meta


def main():
    full = "--pelny" in sys.argv
    existing = {} if full else load_existing()

    if full or not existing:
        events, _ = fetch_all()
        meta = write_all(events)
        print(f"pełny eksport: razem {meta['razem']} wydarzeń, "
              f"zmienionych: {meta['razem']}")
        return

    meta_path = ROOT / "meta.json"
    last = None
    if meta_path.exists():
        last = json.loads(meta_path.read_text(encoding="utf-8")).get(
            "ostatnia_aktualizacja"
        )
    if last:
        since_dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S") - timedelta(days=2)
        since = since_dt.strftime("%Y-%m-%d %H:%M:%S")
    else:
        since = None

    fetched, deleted = fetch_all(since=since)
    changed = 0
    for event in fetched:
        if existing.get(event["id"]) != event:
            existing[event["id"]] = event
            changed += 1
    for item in deleted:
        if existing.pop(item["id"], None) is not None:
            changed += 1

    if changed == 0:
        print(f"przyrostowo: pobrano {len(fetched)}, zmienionych: 0, "
              f"razem {len(existing)} — nic nie zapisano")
        return

    meta = write_all(list(existing.values()))
    print(f"przyrostowo: pobrano {len(fetched)}, zmienionych: {changed}, "
          f"razem {meta['razem']}")


if __name__ == "__main__":
    main()
